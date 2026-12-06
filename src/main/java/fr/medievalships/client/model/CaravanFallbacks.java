package fr.medievalships.client.model;

import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

import fr.medievalships.core.caravan.CaravanSpec;

/**
 * The provisional models of the caravans (1.42.0), made in code, drawn only when the real ones are missing (a visible
 * stand-in, logged once, never a crash):
 *
 * <ul>
 * <li>{@link #wagon}: a plain covered wagon built on the provisional descriptor's measures ({@link CaravanSpec#fallback}),
 * with the bones of the model contract ({@code roue_*}, {@code train_avant}, {@code caisse}, {@code brancards},
 * {@code lanterne_*}), drawn with vanilla block textures ({@link #WAGON_TEXTURES});</li>
 * <li>{@link #horseGeometry} / {@link #horseAnimations}: a simple blocky horse in the Bedrock format, with the bone names
 * of the external horse (the armours follow it) and the gait animations {@code StandIdle}, {@code Walk}, {@code Trot},
 * {@code Canter}, {@code Gallop}, {@code WalkingBackwards}, {@code HeadShake}, {@code TailSwish}, read through
 * {@link BedrockGeo} like the external one, drawn with a vanilla horse texture. The mod's real stand-in horse is
 * {@code models/entity/caravane_cheval.bbmodel}; this one is the last resort.</li>
 * </ul>
 */
public final class CaravanFallbacks {
	/** The textures of the provisional wagon, by index: wood, canvas, dark wood (wheels, shafts), lantern light. */
	public static final List<String> WAGON_TEXTURES = List.of("minecraft:textures/block/spruce_planks.png",
			"minecraft:textures/block/white_wool.png", "minecraft:textures/block/dark_oak_planks.png", "minecraft:textures/block/glowstone.png");
	/** The texture of the provisional horse (a vanilla horse coat, 64x64) by the coat's colour word. */
	public static String horseTexture(String coat) {
		String c = coat == null ? "" : coat.toLowerCase(java.util.Locale.ROOT);
		String name = c.contains("white") || c.contains("blanc") ? "white" : c.contains("black") || c.contains("noir") ? "black"
				: c.contains("chestnut") || c.contains("alezan") ? "chestnut" : c.contains("gray") || c.contains("grey") || c.contains("gris") ? "gray"
				: c.contains("buckskin") || c.contains("cream") || c.contains("isabelle") ? "creamy" : c.contains("roan") || c.contains("rouan")
				? "darkbrown" : "brown";
		return "minecraft:textures/entity/horse/horse_" + name + ".png";
	}

	private CaravanFallbacks() {
	}

	// ------------------------------------------------------------------ wagon

	private static int uuid;

	/** The provisional wagon's {@code .bbmodel} JSON, on the measures of a descriptor (the provisional one in practice). */
	public static JsonObject wagon(CaravanSpec spec) {
		uuid = 0;
		JsonObject out = new JsonObject();
		JsonObject res = new JsonObject();
		res.addProperty("width", 16);
		res.addProperty("height", 16);
		out.add("resolution", res);
		JsonArray textures = new JsonArray();
		for (String t : WAGON_TEXTURES) {
			JsonObject o = new JsonObject();
			o.addProperty("name", t);
			o.addProperty("uv_width", 16);
			o.addProperty("uv_height", 16);
			textures.add(o);
		}
		out.add("textures", textures);
		JsonArray elements = new JsonArray();
		double[] b = spec.bodyBounds();
		double minX = b[0] + 0.1, maxX = b[3] - 0.1, back = b[2] + 0.05, front = Math.min(b[5] - 0.1, spec.hitch()[2] - 0.45);
		double floor = 0.9, wallTop = 2.35, roof = Math.min(b[4] - 0.1, 3.15);
		double fz = spec.frontAxleZ(), rz = spec.rearAxleZ(), fr = spec.frontRadius(), rr = spec.rearRadius(), track = spec.halfTrack();
		double[] h = spec.hitch();
		JsonObject root = group("caravane", 0, 0, 0);
		JsonObject caisse = group("caisse", 0, floor, 0);
		add(caisse, elements, box("plancher", minX, floor, back, maxX, floor + 0.1, front + 0.65, 0));
		add(caisse, elements, box("poutre_g", 0.55, floor - 0.15, back, 0.7, floor, h[2], 2));
		add(caisse, elements, box("poutre_d", -0.7, floor - 0.15, back, -0.55, floor, h[2], 2));
		add(caisse, elements, box("paroi_g", maxX - 0.08, floor + 0.1, back, maxX, wallTop, front, 0));
		add(caisse, elements, box("paroi_d", minX, floor + 0.1, back, minX + 0.08, wallTop, front, 0));
		add(caisse, elements, box("paroi_ar", minX, floor + 0.1, back, maxX, wallTop, back + 0.08, 0));
		add(caisse, elements, box("paroi_av_g", 0.4, floor + 0.1, front - 0.08, maxX, wallTop, front, 0));
		add(caisse, elements, box("paroi_av_d", minX, floor + 0.1, front - 0.08, -0.4, wallTop, front, 0));
		add(caisse, elements, box("linteau", -0.4, 2.0, front - 0.08, 0.4, wallTop, front, 0));
		// the canvas: a flat top and two slanted sides
		double half = (maxX - minX) / 2, mid = (maxX + minX) / 2;
		add(caisse, elements, box("bache_haut", mid - half * 0.55, roof - 0.08, back - 0.05, mid + half * 0.55, roof, front + 0.05, 1));
		JsonObject sideL = box("bache_g", maxX - 0.08, wallTop - 0.1, back - 0.05, maxX, roof + 0.05, front + 0.05, 1);
		rotate(sideL, 0, 0, -28, maxX, wallTop, 0);
		add(caisse, elements, sideL);
		JsonObject sideR = box("bache_d", minX, wallTop - 0.1, back - 0.05, minX + 0.08, roof + 0.05, front + 0.05, 1);
		rotate(sideR, 0, 0, 28, minX, wallTop, 0);
		add(caisse, elements, sideR);
		// the driver's bench and the benches inside
		CaravanSpec.Seat d = spec.seat(0);
		add(caisse, elements, box("banquette", d.x() - 0.7, d.y() - 0.2, d.z() - 0.2, d.x() + 0.7, d.y(), d.z() + 0.2, 2));
		add(caisse, elements, box("dossier", d.x() - 0.7, d.y(), d.z() - 0.3, d.x() + 0.7, d.y() + 0.45, d.z() - 0.2, 2));
		for (int i = 1; i < CaravanSpec.SEATS; i++) {
			CaravanSpec.Seat s = spec.seat(i);
			add(caisse, elements, box("siege_" + i, s.x() - 0.25, floor + 0.1, s.z() - 0.4, s.x() + 0.25, s.y(), s.z() + 0.4, 2));
		}
		root.getAsJsonArray("children").add(caisse);
		// the lanterns at the front corners
		int li = 0;
		for (double[] l : spec.lights()) {
			String side = l[0] >= 0 ? "g" : "d";
			JsonObject lantern = group("lanterne_" + side + (li > 1 ? li : ""), l[0], l[1] + 0.2, l[2]);
			add(lantern, elements, box("lit_cage", l[0] - 0.09, l[1] - 0.15, l[2] - 0.09, l[0] + 0.09, l[1] + 0.12, l[2] + 0.09, 2));
			add(lantern, elements, box("glow_flamme", l[0] - 0.05, l[1] - 0.1, l[2] - 0.05, l[0] + 0.05, l[1] + 0.06, l[2] + 0.05, 3));
			caisse.getAsJsonArray("children").add(lantern);
			li++;
		}
		// the front axle (steers) with its wheels, the rear axle with its wheels
		JsonObject train = group("train_avant", 0, fr, fz);
		add(train, elements, box("essieu_av", -track, fr - 0.05, fz - 0.05, track, fr + 0.05, fz + 0.05, 2));
		train.getAsJsonArray("children").add(wheel("roue_av_g", track, fr, fz, elements));
		train.getAsJsonArray("children").add(wheel("roue_av_d", -track, fr, fz, elements));
		root.getAsJsonArray("children").add(train);
		add(root, elements, box("essieu_ar", -track, rr - 0.05, rz - 0.05, track, rr + 0.05, rz + 0.05, 2));
		root.getAsJsonArray("children").add(wheel("roue_ar_g", track, rr, rz, elements));
		root.getAsJsonArray("children").add(wheel("roue_ar_d", -track, rr, rz, elements));
		// the shafts, from the hitch to the horse's shoulders, and the swingletree
		JsonObject shafts = group("brancards", h[0], h[1], h[2]);
		double len = spec.shaftLength(), sy = h[1] + 0.35;
		add(shafts, elements, box("limon_g", h[0] + 0.52, sy, h[2], h[0] + 0.6, sy + 0.08, h[2] + len, 2));
		add(shafts, elements, box("limon_d", h[0] - 0.6, sy, h[2], h[0] - 0.52, sy + 0.08, h[2] + len, 2));
		add(shafts, elements, box("palonnier", h[0] - 0.6, sy - 0.02, h[2] + 0.3, h[0] + 0.6, sy + 0.06, h[2] + 0.4, 2));
		add(shafts, elements, box("timon_attache", h[0] - 0.06, h[1] - 0.05, h[2] - 0.2, h[0] + 0.06, sy, h[2] + 0.35, 2));
		root.getAsJsonArray("children").add(shafts);
		out.add("elements", elements);
		JsonArray outliner = new JsonArray();
		outliner.add(root);
		out.add("outliner", outliner);
		out.add("animations", new JsonArray());
		return out;
	}

	private static JsonObject wheel(String name, double x, double r, double z, JsonArray elements) {
		JsonObject g = group(name, x, r, z);
		// three squares a third of a quarter turn apart: a twelve-pointed disc whose points reach the radius
		double t = 0.07, s = r / Math.sqrt(2);
		for (int i = 0; i < 3; i++) {
			double th = t - 0.01 * i;
			JsonObject b = box(name + "_" + i, x - th, r - s, z - s, x + th, r + s, z + s, 2);
			if (i > 0) {
				rotate(b, 30 * i, 0, 0, x, r, z);
			}
			add(g, elements, b);
		}
		add(g, elements, box(name + "_moyeu", x - 0.12, r - 0.12, z - 0.12, x + 0.12, r + 0.12, z + 0.12, 2));
		return g;
	}

	/** A group (bone) with its pivot in local blocks. */
	private static JsonObject group(String name, double x, double y, double z) {
		JsonObject g = new JsonObject();
		g.addProperty("name", name);
		g.addProperty("uuid", "fg_" + name);
		g.add("origin", arr(-x * 16, y * 16, -z * 16));
		g.add("rotation", arr(0, 0, 0));
		g.add("children", new JsonArray());
		return g;
	}

	/** A cube in local blocks (x1 < x2...), all faces on one texture. */
	private static JsonObject box(String name, double x1, double y1, double z1, double x2, double y2, double z2, int texture) {
		JsonObject e = new JsonObject();
		e.addProperty("name", name);
		e.addProperty("uuid", "fe_" + (uuid++) + "_" + name);
		e.addProperty("type", "cube");
		e.add("from", arr(-x2 * 16, y1 * 16, -z2 * 16));
		e.add("to", arr(-x1 * 16, y2 * 16, -z1 * 16));
		e.add("origin", arr(0, 0, 0));
		JsonObject faces = new JsonObject();
		for (String f : new String[] {"north", "south", "west", "east", "up", "down"}) {
			JsonObject face = new JsonObject();
			face.add("uv", arr(0, 0, 16, 16));
			face.addProperty("texture", texture);
			faces.add(f, face);
		}
		e.add("faces", faces);
		return e;
	}

	/** Rotates an element (Blockbench degrees) about a pivot in local blocks. */
	private static void rotate(JsonObject e, double rx, double ry, double rz, double x, double y, double z) {
		e.add("rotation", arr(rx, ry, rz));
		e.add("origin", arr(-x * 16, y * 16, -z * 16));
	}

	private static void add(JsonObject group, JsonArray elements, JsonObject element) {
		elements.add(element);
		group.getAsJsonArray("children").add(element.get("uuid").getAsString());
	}

	private static JsonArray arr(double... v) {
		JsonArray a = new JsonArray();
		for (double d : v) {
			a.add(d);
		}
		return a;
	}

	// ------------------------------------------------------------------ horse (Bedrock format)

	/** Opaque patches of a vanilla horse texture (64x64): coat, mane, hoof (u, v, w, h). */
	private static final int[] COAT = {2, 56, 18, 6}, MANE = {57, 41, 2, 12}, HOOF = {48, 33, 4, 3};

	/** The provisional horse's geometry (Bedrock format, pixels, facing -X before its {@code Main} bone's turn). */
	public static JsonObject horseGeometry() {
		JsonArray bones = new JsonArray();
		bone(bones, "Main", null, v(0, 0, 0), v(0, -90, 0));
		bone(bones, "Body", "Main", v(0, 12, 0), null);
		bone(bones, "Front", "Body", v(-8, 25, 0), null);
		bone(bones, "BaseFront", "Front", v(-8, 25, 0), null, cube(v(-13, 17, -6), v(8, 13, 12), COAT));
		legs(bones, "Front", "FrontLeft", "FrontLeftLeg", "HoofFrontLeft", -9, -4);
		legs(bones, "Front", "FrontRight", "FrontRightLeg", "HoofFrontRight", -9, 4);
		bone(bones, "Neck", "Front", v(-12, 27, 0), null);
		bone(bones, "MainNeck1", "Neck", v(-12, 27, 0), null, cube(v(-17, 25, -3), v(7, 9, 6), COAT), cube(v(-20, 31, -3), v(6, 8, 6), COAT));
		bone(bones, "Mane", "MainNeck1", v(-14, 38, 0), null, cube(v(-15, 30, -1), v(3, 10, 2), MANE));
		bone(bones, "Head", "Neck", v(-18, 38, 0), null);
		bone(bones, "Skull", "Head", v(-20, 36, 0), null, cube(v(-27, 34, -3.5), v(9, 6, 7), COAT));
		bone(bones, "Mouth", "Head", v(-25, 34, 0), null, cube(v(-30, 32, -3), v(5, 4, 6), COAT));
		bone(bones, "EarLeft", "Skull", v(-19, 40, -2.5), null, cube(v(-20, 40, -3.5), v(2, 3, 1), COAT));
		bone(bones, "EarRight", "Skull", v(-19, 40, 2.5), null, cube(v(-20, 40, 2.5), v(2, 3, 1), COAT));
		bone(bones, "Middle", "Body", v(0, 26, 0), null, cube(v(-6, 18, -6), v(13, 12, 12), COAT));
		bone(bones, "Back", "Body", v(7, 26, 0), null);
		bone(bones, "Base", "Back", v(7, 26, 0), null, cube(v(6, 17, -6.5), v(10, 14, 13), COAT));
		bone(bones, "Tail", "Back", v(16, 30, 0), null, cube(v(15.5, 17, -1.5), v(3, 13, 3), MANE));
		legs(bones, "Back", "BackLeft", "BackLeftLeg", "HoofBackLeft", 11, -4);
		legs(bones, "Back", "BackRight", "BackRightLeg", "HoofBackRight", 11, 4);
		JsonObject desc = new JsonObject();
		desc.addProperty("identifier", "geometry.medievalships.cheval_provisoire");
		desc.addProperty("texture_width", 64);
		desc.addProperty("texture_height", 64);
		JsonObject geo = new JsonObject();
		geo.add("description", desc);
		geo.add("bones", bones);
		JsonArray list = new JsonArray();
		list.add(geo);
		JsonObject root = new JsonObject();
		root.addProperty("format_version", "1.12.0");
		root.add("minecraft:geometry", list);
		return root;
	}

	private static void legs(JsonArray bones, String parent, String upper, String lower, String hoof, double x, double z) {
		bone(bones, upper, parent, v(x, 25, z), null, cube(v(x - 2.5, 12, z - 2), v(5, 13, 4), COAT));
		bone(bones, lower, upper, v(x, 12, z), null, cube(v(x - 1.5, 3, z - 1.5), v(3, 9, 3), COAT));
		bone(bones, hoof, lower, v(x, 3, z), null, cube(v(x - 2, 0, z - 2), v(4, 3, 4), HOOF));
	}

	private static double[] v(double x, double y, double z) {
		return new double[] {x, y, z};
	}

	private static JsonObject cube(double[] origin, double[] size, int[] patch) {
		JsonObject c = new JsonObject();
		c.add("origin", arr(origin));
		c.add("size", arr(size));
		JsonObject uv = new JsonObject();
		for (String f : new String[] {"north", "south", "west", "east", "up", "down"}) {
			JsonObject face = new JsonObject();
			face.add("uv", arr(patch[0], patch[1]));
			face.add("uv_size", arr(patch[2], patch[3]));
			uv.add(f, face);
		}
		c.add("uv", uv);
		return c;
	}

	private static void bone(JsonArray bones, String name, String parent, double[] pivot, double[] rotation, JsonObject... cubes) {
		JsonObject b = new JsonObject();
		b.addProperty("name", name);
		if (parent != null) {
			b.addProperty("parent", parent);
		}
		b.add("pivot", arr(pivot));
		if (rotation != null) {
			b.add("rotation", arr(rotation));
		}
		if (cubes.length > 0) {
			JsonArray cs = new JsonArray();
			for (JsonObject c : cubes) {
				cs.add(c);
			}
			b.add("cubes", cs);
		}
		bones.add(b);
	}

	/**
	 * The provisional horse's animations (Bedrock format): the legs swing about the horse's side axis (Bedrock Z, the horse
	 * being along X), in the order of each gait, the lower legs folding as they come forward.
	 */
	public static JsonObject horseAnimations() {
		JsonObject anims = new JsonObject();
		// phases of the legs (fraction of the stride): front left, front right, back left, back right
		anims.add("Walk", gait(1.2, 18, new double[] {0.25, 0.75, 0.0, 0.5}, 0.4, 0));
		anims.add("WalkingBackwards", gait(1.4, -14, new double[] {0.25, 0.75, 0.0, 0.5}, 0.3, 0));
		anims.add("Trot", gait(0.7, 28, new double[] {0.0, 0.5, 0.5, 0.0}, 0.9, 1.5));
		anims.add("Canter", gait(0.6, 34, new double[] {0.35, 0.55, 0.0, 0.3}, 1.2, 3));
		anims.add("Gallop", gait(0.48, 42, new double[] {0.42, 0.55, 0.0, 0.12}, 1.4, 5));
		// at rest: breathing, a slow head and tail
		JsonObject idle = anim(4.0, true);
		bones(idle, "Middle").add("scale", keys(4.0, 8, f -> new double[] {1, 1 + 0.012 * Math.sin(2 * Math.PI * f), 1 + 0.012 * Math.sin(2 * Math.PI * f)}));
		bones(idle, "Neck").add("rotation", keys(4.0, 8, f -> new double[] {0, 0, 2.5 * Math.sin(2 * Math.PI * f)}));
		bones(idle, "Tail").add("rotation", keys(4.0, 8, f -> new double[] {6 * Math.sin(2 * Math.PI * f), 0, 0}));
		anims.add("StandIdle", idle);
		JsonObject shake = anim(1.0, false);
		bones(shake, "Neck").add("rotation", keys(1.0, 10, f -> new double[] {18 * Math.sin(6 * Math.PI * f) * Math.sin(Math.PI * f), 0, 0}));
		anims.add("HeadShake", shake);
		JsonObject swish = anim(1.2, false);
		bones(swish, "Tail").add("rotation", keys(1.2, 10, f -> new double[] {28 * Math.sin(4 * Math.PI * f) * Math.sin(Math.PI * f), 0, 0}));
		anims.add("TailSwish", swish);
		JsonObject root = new JsonObject();
		root.addProperty("format_version", "1.8.0");
		root.add("animations", anims);
		return root;
	}

	private static JsonObject gait(double length, double swing, double[] phases, double bob, double pitch) {
		JsonObject a = anim(length, true);
		String[][] legs = {{"FrontLeft", "FrontLeftLeg"}, {"FrontRight", "FrontRightLeg"}, {"BackLeft", "BackLeftLeg"}, {"BackRight", "BackRightLeg"}};
		for (int i = 0; i < 4; i++) {
			double ph = phases[i];
			boolean front = i < 2;
			bones(a, legs[i][0]).add("rotation", keys(length, 12, f -> new double[] {0, 0, swing * Math.sin(2 * Math.PI * (f + ph))}));
			// the lower leg folds while the leg comes forward (front legs fold backwards, hind legs forwards)
			bones(a, legs[i][1]).add("rotation", keys(length, 12, f -> {
				double lift = Math.max(0, Math.cos(2 * Math.PI * (f + ph)));
				return new double[] {0, 0, (front ? -1 : 1) * Math.abs(swing) * 1.1 * lift};
			}));
		}
		bones(a, "Body").add("position", keys(length, 12, f -> new double[] {0, bob * Math.abs(Math.sin(2 * Math.PI * f)), 0}));
		if (pitch != 0) {
			bones(a, "Body").add("rotation", keys(length, 12, f -> new double[] {0, 0, pitch * Math.sin(2 * Math.PI * f)}));
			bones(a, "Neck").add("rotation", keys(length, 12, f -> new double[] {0, 0, -pitch * 1.5 * Math.sin(2 * Math.PI * f + 0.6)}));
		}
		bones(a, "Tail").add("rotation", keys(length, 12, f -> new double[] {0, 0, 4 + 3 * Math.sin(2 * Math.PI * f)}));
		return a;
	}

	private static JsonObject anim(double length, boolean loop) {
		JsonObject a = new JsonObject();
		a.addProperty("loop", loop);
		a.addProperty("animation_length", length);
		a.add("bones", new JsonObject());
		return a;
	}

	private static JsonObject bones(JsonObject anim, String bone) {
		JsonObject bs = anim.getAsJsonObject("bones");
		if (!bs.has(bone)) {
			bs.add(bone, new JsonObject());
		}
		return bs.getAsJsonObject(bone);
	}

	/** Key frames of a channel sampled at n points of a loop of {@code length} seconds (the first again at the end). */
	private static JsonObject keys(double length, int n, java.util.function.DoubleFunction<double[]> f) {
		JsonObject k = new JsonObject();
		for (int i = 0; i <= n; i++) {
			double fr = (double) i / n;
			double[] val = f.apply(fr);
			JsonObject kf = new JsonObject();
			kf.add("post", arr(round(val[0]), round(val[1]), round(val[2])));
			kf.addProperty("lerp_mode", "catmullrom");
			k.add(String.format(java.util.Locale.ROOT, "%.4f", fr * length), kf);
		}
		return k;
	}

	private static double round(double v) {
		return Math.round(v * 1000) / 1000.0;
	}
}
