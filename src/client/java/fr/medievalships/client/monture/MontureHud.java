package fr.medievalships.client.monture;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.RenderTickCounter;
import net.minecraft.util.Arm;

import fr.medievalships.client.caravan.CaravanGearHud;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.HorseBond;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.core.monture.MontureSignal;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.monture.MontureEntity;

/**
 * 1.51.0 (équipe Z) : le HUD du conducteur d'une monture, à l'image de celui des caravanes (mêmes textures) : à droite de
 * la barre d'objets, les trois fers de l'allure (la flèche en arrière), le panneau de la route (les chevrons quand elle la
 * suit seule) ; dessous, les crans d'élan (pleins, creux, celui qui revient se remplit, clignotants au refus), le cran doré
 * d'un repas doré et les cinq cœurs du lien ; en haut de l'écran, la bande du compas quand elle a une destination dans ce
 * monde (le repère doré, la distance, les chevrons quand elle mène). Seulement pour le conducteur, caché avec le HUD (F1)
 * et par le réglage {@code montures.hud}. Rien n'est alloué à chaque image.
 */
public final class MontureHud {
	private static final int CELL = 10, TEX_W = 40, TEX_H = 10;
	private static final int HALF = 60, TOP = 3, HEIGHT = 11;
	private static final double DEG_PER_PX = 1.5;
	/** Le test en jeu : images dessinées, avec la route suivie, avec le compas ; les crans prêts et les cœurs montrés en dernier. */
	public static int frames, followFrames, compassFrames, heartFrames;
	public static int lastSpursShown = -1, lastHeartsShown = -1;
	public static String lastDistanceText = "";

	// ---- lu une fois par tick
	private static boolean has;
	private static double bearing, distance;
	private static int key = -1;
	private static String text = "";
	private static int textWidth;
	private static String parsedDest = "";
	private static double destX, destZ;

	private MontureHud() {
	}

	/** Chaque tick du client : la destination (son cap et sa distance), le texte de la distance quand il change. */
	static void tick(MinecraftClient mc) {
		has = false;
		if (mc.player == null || !(mc.player.getVehicle() instanceof MontureEntity m) || !m.isDriver(mc.player)
				|| (MontureSignal.route(m.zEtat()) & MontureSignal.ROUTE_DEST) == 0) {
			return;
		}
		String d = m.zDest();
		if (d.isEmpty()) {
			return;
		}
		if (!d.equals(parsedDest)) {
			String[] p = d.split(" ");
			try {
				destX = Double.parseDouble(p[0]);
				destZ = Double.parseDouble(p[1]);
				parsedDest = d;
			} catch (RuntimeException bad) {
				return;
			}
		}
		bearing = ShipPose.yawOf(destX - m.getX(), destZ - m.getZ());
		distance = Math.hypot(destX - m.getX(), destZ - m.getZ());
		int k = CaravanRouteAssist.distanceKey(distance);
		if (k != key) {
			key = k;
			text = CaravanRouteAssist.formatKey(k);
			textWidth = mc.textRenderer.getWidth(text);
		}
		has = true;
	}

	public static void render(DrawContext context, RenderTickCounter tickCounter) {
		MinecraftClient mc = MinecraftClient.getInstance();
		MontureSettings s = ConfigManager.server().montures;
		if (!s.hud || mc.player == null || mc.options.hudHidden || mc.player.isSpectator() || !(mc.player.getVehicle() instanceof MontureEntity m)
				|| !m.isDriver(mc.player) || mc.world == null) {
			return;
		}
		float tickDelta = tickCounter.getTickProgress(false);
		int etat = m.zEtat();
		int gear = MontureSignal.gear(etat);
		long now = mc.world.getTime();
		long ct = m.zCueTime();
		MontureSignal cue = MontureSignal.kind(m.zCue());
		double age = ct < 0 ? 1e9 : (now - ct + tickDelta) / 20.0;
		int x = context.getScaledWindowWidth() / 2 + 91 + 8;
		if (mc.player.getMainArm() == Arm.LEFT && !mc.player.getOffHandStack().isEmpty()) {
			x += 30;
		}
		int y = context.getScaledWindowHeight() - 16;
		boolean changed = cue == MontureSignal.DEPART || cue == MontureSignal.ACCELERE || cue == MontureSignal.RALENTIT || cue == MontureSignal.ARRET;
		double glow = changed && age < 1.2 ? 1 - age / 1.2 : 0;
		for (int i = 0; i < 3; i++) {
			boolean on = gear >= i + 1;
			int cx = x + i * (CELL + 1);
			if (on && glow > 0 && i + 1 == gear) {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.TEXTURE, cx, y, 2 * CELL, 0, CELL, CELL, TEX_W, TEX_H, argb(glow));
			}
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.TEXTURE, cx, y, on ? CELL : 0, 0, CELL, CELL, TEX_W, TEX_H,
					on ? 0xFFFFFFFF : 0xC0FFFFFF);
		}
		if (gear == CaravanGears.REVERSE) {
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.TEXTURE, x + 3 * (CELL + 1), y, 3 * CELL, 0, CELL, CELL, TEX_W, TEX_H, 0xFFFFFFFF);
		}
		// le panneau de la route, et les chevrons quand elle la suit seule
		if (MontureSignal.onRoad(etat)) {
			int cx = x + 4 * (CELL + 1) + 2;
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.TERRAIN, cx, y, 0, 0, CELL, CELL, 2 * CELL, TEX_H, 0xE0FFFFFF);
			if (MontureSignal.following(etat)) {
				int frame = (int) (now / 4 % 3);
				context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.FOLLOW, cx, y, frame * CELL, 0, CELL, CELL, 3 * CELL, TEX_H, 0xFFFFFFFF);
				followFrames++;
			}
		}
		int below = context.getScaledWindowHeight() - 7;
		int after = spurs(context, etat, gear, cue, age, x, below);
		hearts(context, m, cue, age, x, after, below);
		compass(context, mc, m, tickDelta, etat);
		frames++;
	}

	/** Les crans d'élan sous les fers ; rend la colonne après eux. */
	private static int spurs(DrawContext context, int etat, int gear, MontureSignal cue, double age, int x, int y) {
		int max = MontureSignal.spursMax(etat), ready = Math.min(MontureSignal.spursReady(etat), max);
		int spur = 7, texW = 21;
		if (max <= 0) {
			lastSpursShown = -1;
			return x;
		}
		boolean fast = gear == CaravanGears.FAST;
		int alpha = fast ? 0xFF : 0x90;
		boolean blink = cue == MontureSignal.REFUS && age < 1.0 && ((int) (age * 8) & 1) == 0;
		for (int i = 0; i < max; i++) {
			int cx = x + i * (spur + 1);
			if (i < ready) {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.SPURS, cx, y, spur, 0, spur, spur, texW, spur, alpha << 24 | 0xFFFFFF);
			} else {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.SPURS, cx, y, 0, 0, spur, spur, texW, spur, blink ? 0xFFFF5040 : alpha << 24 | 0xFFFFFF);
				if (i == ready) {
					int h = (int) Math.round(Math.max(0, Math.min(1, MontureSignal.charge(etat))) * spur);
					if (h > 0) {
						context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.SPURS, cx, y + spur - h, spur, spur - h, spur, h, texW, spur, 0xB0FFFFFF);
					}
				}
			}
		}
		if (cue == MontureSignal.EPERON && age < 0.6 && ready < max) {
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.SPURS, x + ready * (spur + 1), y, 2 * spur, 0, spur, spur, texW, spur,
					argb(1 - age / 0.6));
		}
		lastSpursShown = ready;
		int after = x + max * (spur + 1);
		if (MontureSignal.spursBonus(etat) > 0) {
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.HEARTS, after, y, 3 * spur, 0, spur, spur, 28, spur, alpha << 24 | 0xFFFFFF);
			after += spur + 1;
		}
		return after + 3;
	}

	/** Les cinq cœurs du lien (une monture qui s'attache) ; celui qui vient d'être gagné saute et brille. */
	private static void hearts(DrawContext context, MontureEntity m, MontureSignal cue, double age, int x, int hx, int hy) {
		float level = m.zLien();
		if (level < 0) {
			lastHeartsShown = -1;
			return;
		}
		int cell = 7, texW = 28, n = HorseBond.MAX_HEARTS;
		if (hx + n * (cell + 1) > context.getScaledWindowWidth() - 2) {
			hx = x;
			hy -= 18;
		}
		int hearts = Math.max(0, Math.min(n, (int) Math.floor(level + 1e-4)));
		double fill = Math.max(0, Math.min(1, level - hearts));
		boolean flash = cue == MontureSignal.COEUR && age < 1.4;
		for (int i = 0; i < n; i++) {
			int cx = hx + i * (cell + 1);
			boolean newest = flash && i == hearts - 1;
			if (i < hearts) {
				int hop = newest ? (int) Math.round(2 * Math.sin(Math.PI * Math.min(1, age / 0.5))) : 0;
				context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.HEARTS, cx, hy - hop, cell, 0, cell, cell, texW, cell, 0xFFFFFFFF);
				if (newest) {
					context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.HEARTS, cx, hy - hop, 2 * cell, 0, cell, cell, texW, cell, argb(1 - age / 1.4));
				}
			} else {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.HEARTS, cx, hy, 0, 0, cell, cell, texW, cell, 0xE0FFFFFF);
				if (i == hearts) {
					int h = (int) Math.round(fill * cell);
					if (h > 0) {
						context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.HEARTS, cx, hy + cell - h, cell, cell - h, cell, h, texW, cell, 0xA0FFFFFF);
					}
				}
			}
		}
		heartFrames++;
		lastHeartsShown = hearts;
	}

	/** La bande du compas en haut de l'écran (comme celle des caravanes). */
	private static void compass(DrawContext context, MinecraftClient mc, MontureEntity m, float tickDelta, int etat) {
		if (!has) {
			return;
		}
		double heading = m.getLerpedYaw(tickDelta);
		int cx = context.getScaledWindowWidth() / 2;
		int y0 = TOP, y1 = TOP + HEIGHT;
		context.fill(cx - HALF - 1, y0, cx + HALF + 2, y1, 0x90201810);
		context.fill(cx - HALF - 1, y1, cx + HALF + 2, y1 + 1, 0x60C8A060);
		for (int k = 0; k < 24; k++) {
			double rel = ShipPose.wrapDegrees(k * 15 - heading);
			if (Math.abs(rel) > HALF * DEG_PER_PX - 1) {
				continue;
			}
			int px = cx + (int) Math.round(rel / DEG_PER_PX);
			if (k % 6 == 0) {
				String letter = k == 0 ? "S" : k == 6 ? "O" : k == 12 ? "N" : "E";
				context.drawCenteredTextWithShadow(mc.textRenderer, letter, px + 1, y0 + 2, k == 12 ? 0xFFFF7060 : 0xFFE8DCC0);
			} else {
				context.fill(px, y1 - (k % 2 == 0 ? 4 : 3), px + 1, y1, 0xB0E8DCC0);
			}
		}
		double rel = ShipPose.wrapDegrees(bearing - heading);
		boolean clamped = Math.abs(rel) > HALF * DEG_PER_PX - 3;
		int mx = cx + (int) Math.round(Math.max(-HALF + 3, Math.min(HALF - 3, rel / DEG_PER_PX)));
		if (clamped) {
			int dir = rel > 0 ? 1 : -1;
			for (int i = 0; i < 4; i++) {
				int col = mx + dir * (i - 1);
				context.fill(col, y0 + 2 + i, col + 1, y1 - 2 - i, 0xFFFFC840);
			}
		} else {
			for (int i = 0; i < 4; i++) {
				context.fill(mx - 3 + i, y1 - 1 - i * 2, mx + 4 - i, y1 + 1 - i * 2, 0xFFFFC840);
			}
			context.fill(mx, y0, mx + 1, y1 - 7, 0xFFFFE8A0);
		}
		context.drawCenteredTextWithShadow(mc.textRenderer, text, cx, y1 + 3, 0xFFF0E6C8);
		int route = MontureSignal.route(etat);
		if ((route & MontureSignal.ROUTE_LEADING) != 0) {
			int frame = (int) ((mc.world == null ? 0 : mc.world.getTime()) / 4 % 3);
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.FOLLOW, cx - textWidth / 2 - 13, y1 + 2, frame * 10, 0, 10, 10, 30, 10,
					(route & MontureSignal.ROUTE_WALK) != 0 ? 0xFFFFE080 : 0xFFFFFFFF);
		}
		lastDistanceText = text;
		compassFrames++;
	}

	private static int argb(double a) {
		int al = (int) Math.round(Math.max(0, Math.min(1, a)) * 255);
		return al << 24 | 0xFFFFFF;
	}
}
