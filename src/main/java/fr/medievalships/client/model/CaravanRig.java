package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanPendulum;
import fr.medievalships.core.caravan.CaravanSpec;

/**
 * The procedural animation of a caravan's model (1.42.0), by the names of its bones (the model's contract, §6 of the
 * specification): no key frame, everything follows the caravan's movement.
 *
 * <ul>
 * <li>{@code roue_av_g}, {@code roue_av_d}, {@code roue_ar_g}, {@code roue_ar_d}: roll about their X axis with the distance
 * travelled (front and rear radius from the descriptor); {@code aube_*} (paddle wheels) with the rear wheels;</li>
 * <li>{@code train_avant}: the front axle steers by (horse yaw - caravan yaw); {@code brancards}: the shafts point to the
 * horse (the same angle, less what a parent already turns);</li>
 * <li>{@code caisse}: the suspension (a small pitch when speeding up or braking, a roll in the turns, a light bounce on
 * rough ground), by gait (1.42.0): soft at the walk, a bounce on each beat of the trot, a rocking pitch and roll at the
 * gallop, in step with the horse's stride; a damped jolt at each change of step (its top back speeding up, forward
 * braking, {@link CaravanGears#jolt}) while the shafts tighten;</li>
 * <li>{@code lanterne_*} swing as pendulums ({@link CaravanPendulum}, the client's), {@code banniere_*} wave (faster with
 * speed), {@code bagage_*} jolt on the beats of the gait; {@code engrenage_x_* / _y_ / _z_} turn about their axis,
 * {@code piston_*} go up and down, {@code cristal_*} pulse;</li>
 * <li>1.48.1: {@code tissu_*} and {@code rideau_*}, the cloth of the roof and the curtains, turn about their top edge,
 * outwards only, by their side and the way they hang ({@link CaravanCloth}: read once on the model, posed by the caravan's
 * swing, {@link State#cloth});</li>
 * <li>1.43.0: {@code porte} / {@code porte_*}, the door leaves the descriptor declares ({@code doors},
 * {@link CaravanSpec.Door}), turn by their opening angle times the door's opening ({@link State#door}, its swing:
 * {@link fr.medievalships.core.caravan.CaravanDoor}); a declared leaf the model lacks is skipped
 * ({@link #missingDoors()}), a model without them draws no door.</li>
 * </ul>
 *
 * <p>{@link #prepare} adds to the model's JSON, before it is read, an empty animation naming those bones, so that the
 * model moves them every frame (the others stay baked).
 */
public final class CaravanRig {
	/** Name prefixes of the bones moved by {@link #pose}. */
	public static final List<String> PREFIXES = List.of("roue_", "train_avant", "caisse", "brancards", "lanterne_", "banniere_", "tissu_",
			"rideau_", "bagage_", "engrenage_", "piston_", "cristal_", "aube_", "porte");
	/** The name of the empty animation {@link #prepare} adds. */
	public static final String PROCEDURAL = "_procedural";

	/** What moves the bones this frame. */
	public static final class State {
		/** Distance travelled by the body (blocks, signed: backing up rolls the wheels back). */
		public double distance;
		/** Speed (blocks per tick, signed), its change per tick (positive speeding up), the body's turn (degrees per tick, positive to the right). */
		public double speed, accel, turn;
		/** Horse yaw minus caravan yaw (degrees, positive: the horse turned to the right). */
		public double articulation;
		/** 0..1, how rough the ground is (the body's height changes). */
		public double rough;
		/** Seconds (the world's time, continuous). */
		public double time;
		/** Draw the small details' movement (lanterns, fabrics, gears...)? Beyond the detail distance: no. */
		public boolean details = true;
		/** A number of the caravan, so that two caravans side by side do not wave in step. */
		public double seed;
		/** 1.42.0: seconds since the last change of step and its kick (+1 speeding up, -1 slowing down, 0 none): the jolt. */
		public double joltTime = 99, joltKick;
		/** The horse's stride (0..1, its gait's phase) and how much it walks, trots and gallops (the canter counts as a gallop). */
		public double stride, walk, trot, gallop;
		/** The lanterns' pendulums (degrees, one pair per {@code lanterne_*} bone in the model's order), or null: a plain sway. */
		public double[] swingPitch, swingRoll;
		/** 1.43.0: the rear door's opening, 0 closed .. 1 open (its swing, rebound included). */
		public double door;
		/**
		 * 1.44.0: multiplies the body's roll, pitch and bounce at each gait ({@code caravanes.swayScale}: 1 = 1.43.0, the
		 * default 1.8 sways it clearly more, with a little yaw, a roll at the trot, the lanterns and luggage livelier).
		 */
		public double sway = 1.0;
		/** 1.46.0: the body's tilt on a slope (degrees, positive: nose up on a climb), {@code CaravanSlope.tilt}. */
		public double slope;
		/**
		 * 1.48.1 (team D): the roof cloth's swing this frame ({@link CaravanCloth.Swing}: flare, trail, turn, bumps, the wave's
		 * phase and amplitude, the gait's beat); false: worked out from the speed, the acceleration and the turn alone.
		 */
		public boolean cloth;
		public double clothFlare, clothTrail, clothTurn, clothBump, clothWave, clothWaveAmp, clothBeat;
		/** 1.49.0 (équipe B): the shafts lowered to the ground, the horse unhitched at the camp (0 in harness .. 1 down). */
		public double shaftsDown149;

		/** A copy (the render commands run after every caravan's state is made). */
		public State copy() {
			State c = new State();
			c.distance = distance;
			c.speed = speed;
			c.accel = accel;
			c.turn = turn;
			c.articulation = articulation;
			c.rough = rough;
			c.time = time;
			c.details = details;
			c.seed = seed;
			c.joltTime = joltTime;
			c.joltKick = joltKick;
			c.stride = stride;
			c.walk = walk;
			c.trot = trot;
			c.gallop = gallop;
			c.swingPitch = swingPitch == null ? null : swingPitch.clone();
			c.swingRoll = swingRoll == null ? null : swingRoll.clone();
			c.door = door;
			c.sway = sway;
			c.slope = slope; // 1.46.0
			c.cloth = cloth; // 1.48.1 (team D)
			c.clothFlare = clothFlare;
			c.clothTrail = clothTrail;
			c.clothTurn = clothTurn;
			c.clothBump = clothBump;
			c.clothWave = clothWave;
			c.clothWaveAmp = clothWaveAmp;
			c.clothBeat = clothBeat;
			c.shaftsDown149 = shaftsDown149; // 1.49.0 (équipe B)
			return c;
		}
	}

	/**
	 * 1.49.0 (équipe B): the shafts' pitch once lowered to the ground (Blockbench degrees about x), their tips resting on it
	 * (measured on the models: CaravanRigShaftsTest).
	 */
	public static final float SHAFTS_DOWN_149 = -25f;

	private final BbModel model;
	private final double frontRadius, rearRadius;
	private final List<BbModel.Bone> frontWheels = new ArrayList<>(), rearWheels = new ArrayList<>(), paddles = new ArrayList<>();
	private final List<BbModel.Bone> lanterns = new ArrayList<>(), banners = new ArrayList<>(), fabrics = new ArrayList<>(),
			curtains = new ArrayList<>(), luggage = new ArrayList<>(), gears = new ArrayList<>(), pistons = new ArrayList<>(),
			crystals = new ArrayList<>(), trains = new ArrayList<>(), shafts = new ArrayList<>(), bodies = new ArrayList<>();
	/** Gear axis per gear (0 x, 1 y, 2 z). */
	private final List<Integer> gearAxes = new ArrayList<>();
	/** 1.43.0: the door leaves found in the model, their axis and opening angle; the declared ones it lacks. */
	private final List<BbModel.Bone> doorBones = new ArrayList<>();
	private final List<CaravanSpec.Door> doorSpecs = new ArrayList<>();
	private final List<String> missingDoors = new ArrayList<>();
	/** 1.48.1 (team D): the pans of cloth ({@code tissu_*}, {@code rideau_*}): how each hangs, read once; a scratch for their angles. */
	private final List<CaravanCloth.Pan> cloth;
	private final double[] clothScratch = new double[3];

	public CaravanRig(BbModel model, double frontRadius, double rearRadius) {
		this(model, frontRadius, rearRadius, List.of());
	}

	/** 1.43.0: with the door leaves of the descriptor ({@link CaravanSpec#doors()}). */
	public CaravanRig(BbModel model, double frontRadius, double rearRadius, List<CaravanSpec.Door> doors) {
		this.model = model;
		for (CaravanSpec.Door d : doors == null ? List.<CaravanSpec.Door>of() : doors) {
			BbModel.Bone b = model.bonesByName.get(d.bone());
			if (b == null) {
				for (BbModel.Bone x : model.bones) {
					if (x.name.equalsIgnoreCase(d.bone())) {
						b = x;
						break;
					}
				}
			}
			if (b == null) {
				missingDoors.add(d.bone());
			} else {
				doorBones.add(b);
				doorSpecs.add(d);
			}
		}
		this.frontRadius = Math.max(0.1, frontRadius);
		this.rearRadius = Math.max(0.1, rearRadius);
		for (BbModel.Bone b : model.bones) {
			String n = b.name.toLowerCase(Locale.ROOT);
			if (n.startsWith("roue_av")) {
				frontWheels.add(b);
			} else if (n.startsWith("roue_")) {
				rearWheels.add(b);
			} else if (n.startsWith("aube_")) {
				paddles.add(b);
			} else if (n.startsWith("train_avant")) {
				trains.add(b);
			} else if (n.startsWith("brancards")) {
				shafts.add(b);
			} else if (n.equals("caisse") || n.startsWith("caisse_")) {
				bodies.add(b);
			} else if (n.startsWith("lanterne_")) {
				lanterns.add(b);
			} else if (n.startsWith("banniere_")) {
				banners.add(b);
			} else if (n.startsWith("tissu_")) {
				fabrics.add(b);
			} else if (n.startsWith("rideau_")) {
				curtains.add(b);
			} else if (n.startsWith("bagage_")) {
				luggage.add(b);
			} else if (n.startsWith("engrenage_")) {
				gears.add(b);
				gearAxes.add(n.startsWith("engrenage_y") ? 1 : n.startsWith("engrenage_z") ? 2 : 0);
			} else if (n.startsWith("piston_")) {
				pistons.add(b);
			} else if (n.startsWith("cristal_")) {
				crystals.add(b);
			}
		}
		List<BbModel.Bone> hanging = new ArrayList<>(fabrics);
		hanging.addAll(curtains);
		cloth = List.copyOf(CaravanCloth.pans(model, hanging)); // 1.48.1 (team D)
	}

	/** 1.48.1 (team D): the pans of cloth it turns, how each hangs (the tests, the pivots' report). */
	public List<CaravanCloth.Pan> clothPans() {
		return cloth;
	}

	/** The number of {@code lanterne_*} bones (one pendulum each). */
	public int lanternCount() {
		return lanterns.size();
	}

	/** 1.43.0: the number of door leaves it turns (declared by the descriptor and present in the model). */
	public int doorCount() {
		return doorBones.size();
	}

	/** 1.43.0: the leaves the descriptor declares but the model does not have (logged once by the client). */
	public List<String> missingDoors() {
		return List.copyOf(missingDoors);
	}

	/** 1.43.0: the angle a pose gives a door leaf on its axis (degrees, added to its rest rotation; the gametest). */
	public float doorAngle(BbModel.Pose pose, int i) {
		BbModel.Bone b = doorBones.get(i);
		return b.index < pose.rot.length ? pose.rot[b.index][doorSpecs.get(i).axis()] : 0f;
	}

	/** 1.43.0: the angle a door leaf has when fully open (degrees). */
	public double doorOpenAngle(int i) {
		return doorSpecs.get(i).angle();
	}

	/** The number of bones it moves (the gametest logs it). */
	public int movedBones() {
		return frontWheels.size() + rearWheels.size() + paddles.size() + trains.size() + shafts.size() + bodies.size() + lanterns.size()
				+ banners.size() + fabrics.size() + curtains.size() + luggage.size() + gears.size() + pistons.size() + crystals.size() + doorBones.size();
	}

	/** Has the model a bone of each wheel, the front axle and the shafts (the audit of a team's model)? */
	public List<String> missingBones() {
		List<String> out = new ArrayList<>();
		for (String n : new String[] {"roue_av_g", "roue_av_d", "roue_ar_g", "roue_ar_d", "train_avant", "caisse", "brancards"}) {
			if (!model.hasBone(n)) {
				out.add(n);
			}
		}
		return out;
	}

	/**
	 * Adds an empty animation {@link #PROCEDURAL} to a model's JSON naming every bone {@link #pose} moves, so that
	 * {@link BbModel} transforms them every frame instead of baking them. Returns the number of bones named.
	 */
	public static int prepare(JsonObject bbmodel) {
		List<String> names = new ArrayList<>();
		if (bbmodel.has("outliner") && bbmodel.get("outliner").isJsonArray()) {
			collect(bbmodel.getAsJsonArray("outliner"), names);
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
			animators.add("proc_" + n, an);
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

	private static void collect(JsonArray children, List<String> out) {
		for (JsonElement e : children) {
			if (!e.isJsonObject()) {
				continue;
			}
			JsonObject g = e.getAsJsonObject();
			String name = g.has("name") ? g.get("name").getAsString() : "";
			String n = name.toLowerCase(Locale.ROOT);
			for (String p : PREFIXES) {
				if (n.startsWith(p)) {
					if (!out.contains(name)) {
						out.add(name);
					}
					break;
				}
			}
			if (g.has("children") && g.get("children").isJsonArray()) {
				collect(g.getAsJsonArray("children"), out);
			}
		}
	}

	/** Sets the bones of a pose (reset by the caller) for this frame. */
	public void pose(BbModel.Pose pose, State s) {
		// wheels: rolling forward turns them about -X (the top of the wheel goes forward, +Z local, -Z Blockbench)
		float front = (float) -Math.toDegrees(s.distance / frontRadius);
		float rear = (float) -Math.toDegrees(s.distance / rearRadius);
		for (BbModel.Bone b : frontWheels) {
			set(pose.rot, b, front % 360f, 0, 0);
		}
		for (BbModel.Bone b : rearWheels) {
			set(pose.rot, b, rear % 360f, 0, 0);
		}
		for (BbModel.Bone b : paddles) {
			set(pose.rot, b, rear % 360f, 0, 0);
		}
		// the front axle and the shafts: a positive Blockbench yaw turns them to the left, the articulation is positive to the right
		float steer = (float) -s.articulation;
		for (BbModel.Bone b : trains) {
			set(pose.rot, b, 0, steer, 0);
		}
		double seed = s.seed;
		double t = s.time;
		double v = Math.min(1, Math.abs(s.speed) / 0.26);
		// the change of step: a damped spring (the shafts tighten as the horse pulls, slacken as it holds back)
		double jolt = CaravanGears.jolt(s.joltTime, s.joltKick);
		double beat = Math.PI * 2 * s.stride;
		float shaftPitch = (float) (1.4 * jolt + (0.35 * s.trot + 0.5 * s.gallop) * Math.sin(2 * beat));
		shaftPitch += (float) (SHAFTS_DOWN_149 * Math.max(0, Math.min(1, s.shaftsDown149))); // 1.49.0 (équipe B): unhitched, on the ground
		for (BbModel.Bone b : shafts) {
			float inherited = 0;
			for (BbModel.Bone a = b.parent(); a != null; a = a.parent()) {
				if (trains.contains(a)) {
					inherited += steer;
				}
			}
			set(pose.rot, b, shaftPitch, steer - inherited, 0);
		}
		// the body on its springs: its top back when speeding up (+X Blockbench), forward when braking; roll outwards in the
		// turns (turn > 0 to the right: the top to the left, +Z Blockbench); a bounce; by gait, in step with the stride
		double gaits = s.walk + s.trot + s.gallop;
		double pitch = clamp(s.accel * 220, -2.5, 2.5) + 1.8 * jolt;
		pitch += Double.isFinite(s.slope) ? clamp(s.slope, -8, 8) : 0; // 1.46.0: nose up on a climb, down on a descent
		double roll = clamp(s.turn * v * 1.4, -2.5, 2.5);
		double bounce = (gaits > 0.01 ? 0.08 : 0.25) * v * Math.sin(t * (9 + 5 * v) + seed) + s.rough * 1.6 * v * Math.sin(t * (9 + 5 * v) + seed);
		// walk: a soft sway on each of its four beats; trot: a bounce on each of its two; gallop: a rocking pitch and roll
		// 1.44.0: the gait's part times the sway (1 = 1.43.0); past 1, a roll at the trot, more at the walk, and a little yaw
		double sway = Double.isFinite(s.sway) ? clamp(s.sway, 0, 3) : 1;
		double extra = Math.max(0, sway - 1) / 0.8;
		bounce += sway * (s.walk * 0.12 * Math.sin(4 * beat) + s.trot * 0.55 * (2 * Math.abs(Math.sin(beat)) - 1.2) + s.gallop * 0.45 * Math.sin(beat));
		pitch += sway * (s.gallop * 1.1 * Math.sin(beat + 0.6) + s.trot * 0.25 * Math.sin(2 * beat));
		roll += sway * (s.gallop * 0.5 * Math.sin(beat + 1.7) + s.walk * 0.15 * Math.sin(2 * beat))
				+ extra * (s.walk * 0.25 * Math.sin(2 * beat + 0.4) + s.trot * 0.7 * Math.sin(beat + 0.9) + s.gallop * 0.35 * Math.sin(beat + 2.4));
		double yaw = extra * (s.walk * 0.2 * Math.sin(2 * beat + 1.1) + s.trot * 0.3 * Math.sin(beat + 2.0) + s.gallop * 0.45 * Math.sin(beat + 0.2));
		for (BbModel.Bone b : bodies) {
			set(pose.rot, b, (float) (pitch + 0.25 * bounce), (float) yaw, (float) roll);
			set(pose.pos, b, 0, (float) (0.35 * bounce), 0);
		}
		// 1.43.0: the door leaves (even far away: an open door shows), by their angle times the opening
		double open = Double.isFinite(s.door) ? clamp(s.door, 0, 1) : 0;
		for (int k = 0; k < doorBones.size(); k++) {
			CaravanSpec.Door d = doorSpecs.get(k);
			float a = (float) (d.angle() * open);
			set(pose.rot, doorBones.get(k), d.axis() == 0 ? a : 0, d.axis() == 1 ? a : 0, d.axis() == 2 ? a : 0);
		}
		if (!s.details) {
			return;
		}
		int i = 0;
		for (BbModel.Bone b : lanterns) {
			double ph = seed + i * 1.7;
			double swingX, swingZ;
			if (s.swingPitch != null && i < s.swingPitch.length) {
				// the pendulum, and the shiver of the road
				swingX = s.swingPitch[i] + (0.4 + 1.2 * v * (s.trot + s.gallop)) * Math.max(1, sway) * Math.sin(t * 7.3 + ph);
				swingZ = s.swingRoll[i] + 0.3 * Math.sin(t * 2.3 + ph * 1.3);
			} else {
				swingX = clamp(-s.accel * 900, -14, 14) + (1.5 + 5 * v + 4 * s.rough) * Math.sin(t * 3.1 + ph);
				swingZ = clamp(-s.turn * 3.5, -14, 14) + (1.0 + 3 * v) * Math.sin(t * 2.3 + ph * 1.3);
			}
			set(pose.rot, b, (float) swingX, 0, (float) swingZ);
			i++;
		}
		// the cloth flutters faster with speed, and faster still at the gallop
		double flutter = 1 + 0.6 * s.gallop + 0.25 * s.trot;
		i = 0;
		for (BbModel.Bone b : banners) {
			double ph = seed + i++ * 2.1;
			set(pose.rot, b, 0, (float) ((4 + 12 * v) * Math.sin(t * (2.2 + 3 * v) * flutter + ph)), (float) (2 * Math.sin(t * 1.3 * flutter + ph)));
		}
		// 1.48.1 (team D): the roof's cloth and the curtains, each about its top edge, outwards (CaravanCloth); without the
		// caravan's swing, its values at this speed
		if (!cloth.isEmpty()) {
			if (s.cloth) {
				CaravanCloth.pose(pose, cloth, s.clothFlare, s.clothTrail, s.clothTurn, s.clothBump, s.clothWave, s.clothWaveAmp, s.clothBeat, s.stride,
						seed, clothScratch);
			} else {
				double vv = Math.min(1.2, Math.abs(s.speed) / 0.26);
				double forward = s.speed >= 0 ? vv : -0.4 * vv;
				double beatAmp = (1.2 * s.walk + 4.5 * s.trot + 6 * s.gallop) * Math.min(1, vv * 2.5);
				CaravanCloth.pose(pose, cloth, CaravanCloth.flareFor(vv), CaravanCloth.trailFor(forward, s.accel), CaravanCloth.turnFor(s.speed, s.turn), 0,
						t * 2 * Math.PI * (0.55 + 2.2 * Math.min(1, vv)) + seed, 0.9 + 7 * Math.min(1, vv), beatAmp, s.stride, seed, clothScratch);
			}
		}
		i = 0;
		for (BbModel.Bone b : luggage) {
			double ph = seed + i++ * 2.7;
			double hop;
			if (gaits > 0.01) {
				// on the beats of the gait: barely at the walk, a hop on each beat of the trot, a toss at each gallop stride
				double beats = Math.abs(Math.sin(2 * beat + ph * 0.3));
				hop = beats * (0.1 * s.walk + 0.5 * s.trot + 0.75 * s.gallop) + Math.abs(Math.sin(t * (7 + 4 * v) + ph)) * 0.8 * s.rough * v;
			} else {
				hop = Math.abs(Math.sin(t * (7 + 4 * v) + ph)) * (0.15 + 0.6 * v + 0.8 * s.rough) * (v > 0.02 ? 1 : 0.15);
			}
			hop *= Math.sqrt(Math.max(1, sway)); // 1.44.0: the luggage livelier with the sway
			hop += Math.max(0, jolt) * 0.3;
			set(pose.pos, b, 0, (float) hop, 0);
			set(pose.rot, b, (float) (0.6 * jolt), 0, (float) (0.8 * v * Math.sin(t * 5 + ph) * (1 + s.gallop)));
		}
		double engine = s.distance * 60 + t * 40;
		for (int g = 0; g < gears.size(); g++) {
			float a = (float) ((g % 2 == 0 ? engine : -engine * 1.3) % 360);
			int axis = gearAxes.get(g);
			set(pose.rot, gears.get(g), axis == 0 ? a : 0, axis == 1 ? a : 0, axis == 2 ? a : 0);
		}
		i = 0;
		for (BbModel.Bone b : pistons) {
			set(pose.pos, b, 0, (float) (1.5 * Math.sin(engine * Math.PI / 180 * 2 + i++ * Math.PI / 2)), 0);
		}
		i = 0;
		for (BbModel.Bone b : crystals) {
			double pulse = 1 + 0.05 * Math.sin(t * 2.4 + seed + i * 1.9);
			set(pose.scale, b, (float) pulse, (float) pulse, (float) pulse);
			set(pose.rot, b, 0, (float) (3 * Math.sin(t * 0.8 + i)), 0);
			i++;
		}
	}

	private static void set(float[][] arr, BbModel.Bone b, float x, float y, float z) {
		if (b.index < arr.length) {
			arr[b.index][0] = x;
			arr[b.index][1] = y;
			arr[b.index][2] = z;
		}
	}

	private static double clamp(double v, double lo, double hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
