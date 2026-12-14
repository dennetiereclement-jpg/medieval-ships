package fr.medievalships.core.monture;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

/**
 * 1.50.0 (équipe F) : le modèle de secours d'une monture dont le {@code .bbmodel} manque ou ne se lit pas (une fiche livrée
 * avant son modèle, un pack qui le casse) : quelques boîtes aux os du contrat (§1.3) à la taille de la fiche, dessinées avec
 * des textures du jeu de base. Il se monte, se conduit et s'anime comme les autres : le serveur en lit les places et
 * l'encombrement ({@link MontureModelInfo#fallback}), le client le dessine.
 *
 * <p>Il est construit dans le repère du modèle, avant l'échelle de la fiche (la taille de la fiche divisée par son échelle),
 * pour que l'échelle s'applique à lui comme à un vrai modèle.
 */
public final class MontureFallbackModel {
	/** Les textures du jeu de base, par indice : métal clair, métal sombre, bois, lueur. */
	public static final String[] TEXTURES = {"minecraft:textures/block/iron_block.png", "minecraft:textures/block/netherite_block.png",
			"minecraft:textures/block/spruce_planks.png", "minecraft:textures/block/glowstone.png"};
	private static final int METAL = 0, DARK = 1, WOOD = 2, GLOW = 3;

	private int uuid;
	private final JsonArray elements = new JsonArray();

	private MontureFallbackModel() {
	}

	/** Le JSON du modèle de secours de cette fiche. */
	public static JsonObject build(MontureFiche f) {
		return new MontureFallbackModel().make(f);
	}

	private JsonObject make(MontureFiche f) {
		double k = f.echelle() > 0 ? f.echelle() : 1.0;
		double w = Math.max(0.4, f.largeur() / k), h = Math.max(0.5, f.hauteur() / k);
		JsonObject root = group("root", 0, 0, 0);
		if (f.sorte().vehicule()) {
			vehicle(f, root, w, h);
		} else {
			animal(f, root, w, h);
		}
		JsonObject out = new JsonObject();
		out.addProperty("name", "secours_" + f.id());
		JsonObject res = new JsonObject();
		res.addProperty("width", 16);
		res.addProperty("height", 16);
		out.add("resolution", res);
		JsonArray textures = new JsonArray();
		for (String t : TEXTURES) {
			JsonObject o = new JsonObject();
			o.addProperty("name", t);
			o.addProperty("uv_width", 16);
			o.addProperty("uv_height", 16);
			textures.add(o);
		}
		out.add("textures", textures);
		out.add("elements", elements);
		JsonArray outliner = new JsonArray();
		outliner.add(root);
		out.add("outliner", outliner);
		out.add("animations", new JsonArray());
		return out;
	}

	// ------------------------------------------------------------------ animal

	private void animal(MontureFiche f, JsonObject root, double w, double h) {
		boolean biped = f.allure() == MontureFiche.Allure.BIPEDE;
		boolean low = f.allure() == MontureFiche.Allure.RAMPANT;
		double len = biped ? Math.max(0.8, w * 1.3) : Math.max(1.2, w * 1.8);
		double legH = low ? h * 0.22 : biped ? h * 0.48 : h * 0.42;
		double bodyH = Math.max(0.3, h * (low ? 0.45 : 0.32));
		double top = legH + bodyH;
		double hw = w * (biped ? 0.32 : 0.4);
		JsonObject body = group("body", 0, legH + bodyH / 2, 0);
		add(body, box("tronc", -hw, legH, -len / 2, hw, top, len / 2, METAL));
		child(root, body);
		// la selle et la place du conducteur sur le dos
		JsonObject saddle = group("saddle", 0, top, 0);
		add(saddle, box("selle", -hw * 0.7, top, -0.25, hw * 0.7, top + 0.08, 0.25, WOOD));
		child(body, saddle);
		child(body, group("seat_0", 0, top + 0.08, 0));
		for (int i = 1; i < f.places(); i++) {
			child(body, group("seat_" + i, 0, top + 0.08, -0.55 * i));
		}
		// le cou et la tête à l'avant (+z)
		double nz = len / 2, ny = top - bodyH * 0.2;
		JsonObject neck = group("neck", 0, ny, nz - 0.1);
		double neckTop = Math.min(h - 0.25, ny + Math.max(0.25, h * 0.25));
		add(neck, box("cou", -0.13, ny, nz - 0.2, 0.13, neckTop, nz + 0.12, METAL));
		JsonObject head = group("head", 0, neckTop, nz);
		double hs = Math.max(0.18, Math.min(0.32, w * 0.28));
		add(head, box("crane", -hs, neckTop - hs * 0.6, nz - 0.05, hs, neckTop + hs * 0.8, nz + hs * 2.2, METAL));
		add(head, box("glow_oeil_g", hs - 0.02, neckTop + hs * 0.2, nz + hs * 1.4, hs + 0.02, neckTop + hs * 0.45, nz + hs * 1.7, GLOW));
		add(head, box("glow_oeil_d", -hs - 0.02, neckTop + hs * 0.2, nz + hs * 1.4, -hs + 0.02, neckTop + hs * 0.45, nz + hs * 1.7, GLOW));
		JsonObject jaw = group("jaw", 0, neckTop - hs * 0.5, nz + hs * 0.4);
		add(jaw, box("machoire", -hs * 0.7, neckTop - hs * 0.9, nz + hs * 0.4, hs * 0.7, neckTop - hs * 0.55, nz + hs * 2.0, DARK));
		child(head, jaw);
		child(neck, head);
		child(body, neck);
		// la queue à l'arrière (-z)
		JsonObject tail = group("tail", 0, top - 0.1, -len / 2);
		add(tail, box("queue", -0.06, top - 0.18, -len / 2 - 0.4, 0.06, top - 0.06, -len / 2, DARK));
		JsonObject tail2 = group("tail_2", 0, top - 0.12, -len / 2 - 0.4);
		add(tail2, box("queue_2", -0.05, top - 0.17, -len / 2 - 0.75, 0.05, top - 0.07, -len / 2 - 0.4, DARK));
		JsonObject tail3 = group("tail_3", 0, top - 0.12, -len / 2 - 0.75);
		add(tail3, box("queue_3", -0.04, top - 0.16, -len / 2 - 1.0, 0.04, top - 0.08, -len / 2 - 0.75, DARK));
		child(tail2, tail3);
		child(tail, tail2);
		child(body, tail);
		// les pattes (gauche = +x), en deux segments
		if (biped) {
			leg(root, "leg_l", hw * 0.6, 0, legH);
			leg(root, "leg_r", -hw * 0.6, 0, legH);
		} else {
			double lz = len / 2 - 0.2, lx = hw - 0.1;
			leg(root, "leg_fl", lx, lz, legH);
			leg(root, "leg_fr", -lx, lz, legH);
			leg(root, "leg_bl", lx, -lz, legH);
			leg(root, "leg_br", -lx, -lz, legH);
		}
		// l'attelage tire vers l'avant
		child(root, group("hitch_0", 0, legH, -len / 2 - 0.2));
	}

	private void leg(JsonObject root, String name, double x, double z, double legH) {
		double t = 0.09;
		JsonObject up = group(name, x, legH, z);
		add(up, box(name + "_haut", x - t, legH / 2, z - t, x + t, legH, z + t, METAL));
		JsonObject low = group(name + "_low", x, legH / 2, z);
		add(low, box(name + "_bas", x - t * 0.8, 0, z - t * 0.8, x + t * 0.8, legH / 2, z + t * 0.8, DARK));
		child(up, low);
		child(root, up);
	}

	// ------------------------------------------------------------------ véhicule

	private void vehicle(MontureFiche f, JsonObject root, double w, double h) {
		boolean skids = f.allure() == MontureFiche.Allure.PATINS;
		boolean twoWheels = !skids && f.places() <= 1 && f.propulsion() == MontureFiche.Propulsion.MOTEUR;
		double len = twoWheels ? Math.max(1.6, w * 2.2) : Math.max(2.0, w * 1.6);
		double hw = twoWheels ? Math.min(0.3, w * 0.3) : w / 2 - 0.05;
		double r = skids ? 0.0 : Math.max(0.25, Math.min(0.5, h * 0.22));
		double floor = skids ? 0.35 : r + 0.1;
		double top = Math.max(floor + 0.4, Math.min(h - 0.2, floor + 0.7));
		JsonObject body = group("body", 0, floor, 0);
		add(body, box("plancher", -hw, floor, -len / 2, hw, floor + 0.12, len / 2, WOOD));
		add(body, box("caisse", -hw, floor + 0.12, -len / 2, hw, top, -len / 2 + Math.min(0.9, len * 0.4), METAL));
		add(body, box("banc", -hw * 0.8, floor + 0.12, -0.15, hw * 0.8, floor + 0.45, 0.2, WOOD));
		if (f.propulsion() == MontureFiche.Propulsion.VAPEUR || f.propulsion() == MontureFiche.Propulsion.MOTEUR) {
			add(body, box("chaudiere", -0.22, floor + 0.12, -len / 2 + 0.05, 0.22, top + 0.3, -len / 2 + 0.5, DARK));
			child(body, group("smoke_0", 0, top + 0.5, -len / 2 + 0.28));
			JsonObject gear = group("gear_x_1", hw, floor + 0.3, -len / 2 + 0.3);
			add(gear, box("engrenage", hw, floor + 0.1, -len / 2 + 0.1, hw + 0.06, floor + 0.5, -len / 2 + 0.5, DARK));
			child(body, gear);
		}
		if (f.propulsion() == MontureFiche.Propulsion.VENT) {
			JsonObject mast = group("mast", 0, floor + 0.12, -0.3);
			add(mast, box("mat", -0.05, floor + 0.12, -0.35, 0.05, Math.max(h, floor + 1.5), -0.25, WOOD));
			JsonObject boom = group("boom", 0, floor + 0.6, -0.3);
			add(boom, box("bome", -0.03, floor + 0.57, -1.3, 0.03, floor + 0.63, -0.3, WOOD));
			child(mast, boom);
			JsonObject sail = group("sail", 0, floor + 0.65, -0.3);
			add(sail, box("voile", -0.01, floor + 0.65, -1.25, 0.01, Math.max(h, floor + 1.5) - 0.1, -0.35, WOOD));
			child(mast, sail);
			child(body, mast);
		}
		JsonObject lantern = group("lantern_1", hw - 0.05, top, len / 2 - 0.1);
		add(lantern, box("glow_lanterne", hw - 0.1, top - 0.15, len / 2 - 0.15, hw, top, len / 2 - 0.05, GLOW));
		child(body, lantern);
		child(root, body);
		for (int i = 0; i < Math.max(1, f.places()); i++) {
			double sz = 0.1 - 0.6 * (i / 2), sx = f.places() > 1 ? (i % 2 == 0 ? 0.25 : -0.25) * Math.min(1, hw / 0.5) : 0;
			if (i == 0 && f.places() > 1) {
				sx = 0.25 * Math.min(1, hw / 0.5);
			}
			child(root, group("seat_" + i, sx, floor + 0.45, sz));
		}
		if (skids) {
			for (int s = 0; s < 2; s++) {
				double x = s == 0 ? hw - 0.05 : -hw + 0.05;
				JsonObject skid = group(s == 0 ? "skid_l" : "skid_r", x, 0.05, 0);
				add(skid, box(s == 0 ? "patin_g" : "patin_d", x - 0.04, 0, -len / 2, x + 0.04, 0.08, len / 2 + 0.25, DARK));
				add(skid, box(s == 0 ? "montant_g" : "montant_d", x - 0.03, 0.08, -0.1, x + 0.03, floor, 0.1, DARK));
				child(root, skid);
			}
		} else if (twoWheels) {
			JsonObject fork = group("fork", 0, r, len / 2 - r);
			child(fork, wheel("wheel_f", 0, r, len / 2 - r));
			JsonObject bar = group("handlebar", 0, top, len / 2 - r - 0.1);
			add(bar, box("guidon", -0.35, top - 0.03, len / 2 - r - 0.13, 0.35, top + 0.03, len / 2 - r - 0.07, DARK));
			child(fork, bar);
			child(root, fork);
			child(root, wheel("wheel_b", 0, r, -len / 2 + r));
		} else {
			double fz = len / 2 - r - 0.05, bz = -len / 2 + r + 0.05, track = hw + 0.06;
			JsonObject steer = group("steer_front", 0, r, fz);
			child(steer, wheel("wheel_fl", track, r, fz));
			child(steer, wheel("wheel_fr", -track, r, fz));
			child(root, steer);
			child(root, wheel("wheel_bl", track, r, bz));
			child(root, wheel("wheel_br", -track, r, bz));
		}
		if (f.animaux() > 0) {
			double sy = floor * 0.8;
			JsonObject shaft = group("shaft", 0, sy, len / 2);
			add(shaft, box("timon", -0.05, sy - 0.04, len / 2, 0.05, sy + 0.04, len / 2 + 1.2, WOOD));
			child(root, shaft);
			for (int i = 0; i < f.animaux(); i++) {
				double x = f.animaux() > 1 ? (i % 2 == 0 ? 0.75 : -0.75) : 0;
				child(root, group("hitch_" + i, x, 0, len / 2 + 1.6 + 2.4 * (i / 2)));
			}
		}
	}

	/**
	 * Une roue (son os {@code wheel_*}, son moyeu à {@code r} du sol) : deux carrés croisés à 45°, une étoile à huit pointes
	 * toutes à {@code r} du moyeu ; celle du bas touche le sol, sans y entrer. Avant la 1.54.0, leurs demi-côtés valaient
	 * {@code r·cos 22,5°} : la pointe du carré tourné descendait de 0,31·r sous le sol.
	 */
	private JsonObject wheel(String name, double x, double r, double z) {
		JsonObject g = group(name, x, r, z);
		double t = 0.06, a = r / Math.sqrt(2);
		add(g, box(name + "_a", x - t, r - a, z - a, x + t, r + a, z + a, DARK));
		JsonObject b = box(name + "_b", x - t + 0.01, r - a, z - a, x + t - 0.01, r + a, z + a, DARK);
		b.add("rotation", arr(45, 0, 0));
		b.add("origin", arr(-x * 16, r * 16, -z * 16));
		add(g, b);
		return g;
	}

	// ------------------------------------------------------------------ JSON

	/** Un groupe (os) dont le pivot est en blocs du jeu (avant +z, gauche +x). */
	private static JsonObject group(String name, double x, double y, double z) {
		JsonObject g = new JsonObject();
		g.addProperty("name", name);
		g.addProperty("uuid", "ms_" + name);
		g.add("origin", arr(-x * 16, y * 16, -z * 16));
		g.add("rotation", arr(0, 0, 0));
		g.add("children", new JsonArray());
		return g;
	}

	/** Un cube en blocs du jeu (x1 < x2...), toutes ses faces sur une texture. */
	private JsonObject box(String name, double x1, double y1, double z1, double x2, double y2, double z2, int texture) {
		JsonObject e = new JsonObject();
		e.addProperty("name", name);
		e.addProperty("uuid", "me_" + (uuid++) + "_" + name);
		e.addProperty("type", "cube");
		e.add("from", arr(-Math.max(x1, x2) * 16, Math.min(y1, y2) * 16, -Math.max(z1, z2) * 16));
		e.add("to", arr(-Math.min(x1, x2) * 16, Math.max(y1, y2) * 16, -Math.min(z1, z2) * 16));
		e.add("origin", arr(0, 0, 0));
		JsonObject faces = new JsonObject();
		for (String side : new String[] {"north", "south", "west", "east", "up", "down"}) {
			JsonObject face = new JsonObject();
			face.add("uv", arr(0, 0, 16, 16));
			face.addProperty("texture", texture);
			faces.add(side, face);
		}
		e.add("faces", faces);
		return e;
	}

	private void add(JsonObject group, JsonObject element) {
		elements.add(element);
		group.getAsJsonArray("children").add(element.get("uuid").getAsString());
	}

	private static void child(JsonObject parent, JsonObject group) {
		parent.getAsJsonArray("children").add(group);
	}

	private static JsonArray arr(double... v) {
		JsonArray a = new JsonArray();
		for (double d : v) {
			a.add(Math.round(d * 1000.0) / 1000.0);
		}
		return a;
	}
}
