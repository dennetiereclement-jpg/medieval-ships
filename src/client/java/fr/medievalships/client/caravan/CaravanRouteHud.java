package fr.medievalships.client.caravan;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.RenderTickCounter;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.data.ConfigManager;

/**
 * The driver's compass strip (1.47.0, team A): when his caravan has a destination in this world, a small strip at the top
 * of the screen shows the directions around the horse's heading (a mark every 15 degrees, N / E / S / O) and the
 * destination's (a golden mark, an arrow at the edge when it is behind), its distance under it ("350 m", "1,2 km") and, while
 * the horse leads by itself, the climbing chevrons of the road sign beside it. Only for the driver, hidden with the HUD (F1)
 * and by {@code caravanes.routeHud}.
 *
 * <p>Nothing is allocated per frame: the destination's bearing and distance are read once a tick ({@link #tick}), the
 * distance's text is made again only when the number shown changes.
 */
public final class CaravanRouteHud {
	/** The strip: its half width (pixels), the degrees per pixel, its top and height. */
	private static final int HALF = 60, TOP = 3, HEIGHT = 11;
	private static final double DEG_PER_PX = 1.5;
	/** Frames drawn, with the horse leading, and the distance shown last (the gametest). */
	public static int frames, leadFrames;
	public static String lastText = "";
	/** The bearing marker's offset from the middle last drawn (pixels; the gametest), and whether it was clamped at an edge. */
	public static int lastMarker;
	public static boolean lastClamped;

	// ---- read once a tick (client thread)
	private static boolean has;
	private static double bearing, distance;
	private static int key = -1;
	private static String text = "";
	private static int textWidth;

	private CaravanRouteHud() {
	}

	/** Each client tick: the destination's bearing (world yaw, from the horse) and distance, the distance's text when it changes. */
	public static void tick(MinecraftClient mc) {
		has = false;
		if (mc.player == null || !(mc.player.getVehicle() instanceof CaravanEntity c) || !c.isDriver(mc.player) || (c.routeState() & 1) == 0) {
			return;
		}
		float x = c.routeX(), z = c.routeZ();
		if (Float.isNaN(x) || Float.isNaN(z)) {
			return;
		}
		double[] h = c.horseWorldXZ();
		bearing = ShipPose.yawOf(x - h[0], z - h[1]);
		distance = CaravanCall.distance(h[0], h[1], c.horseYaw(1f), x, z);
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
		CaravanSettings s = ConfigManager.server().caravanes;
		if (!has || !s.routeHud || mc.player == null || mc.options.hudHidden || mc.player.isSpectator()
				|| !(mc.player.getVehicle() instanceof CaravanEntity c) || !c.isDriver(mc.player)) {
			return;
		}
		float tickDelta = tickCounter.getTickProgress(false);
		double heading = c.horseYaw(tickDelta);
		int cx = context.getScaledWindowWidth() / 2;
		int y0 = TOP, y1 = TOP + HEIGHT;
		context.fill(cx - HALF - 1, y0, cx + HALF + 2, y1, 0x90201810);
		context.fill(cx - HALF - 1, y1, cx + HALF + 2, y1 + 1, 0x60C8A060);
		// a mark every 15 degrees, longer at the four points (S = yaw 0, O = 90, N = 180, E = 270)
		for (int k = 0; k < 24; k++) {
			double rel = ShipPose.wrapDegrees(k * 15 - heading);
			if (Math.abs(rel) > HALF * DEG_PER_PX - 1) {
				continue;
			}
			int px = cx + (int) Math.round(rel / DEG_PER_PX);
			boolean cardinal = k % 6 == 0;
			if (cardinal) {
				String letter = k == 0 ? "S" : k == 6 ? "O" : k == 12 ? "N" : "E";
				context.drawCenteredTextWithShadow(mc.textRenderer, letter, px + 1, y0 + 2, k == 12 ? 0xFFFF7060 : 0xFFE8DCC0);
			} else {
				context.fill(px, y1 - (k % 2 == 0 ? 4 : 3), px + 1, y1, 0xB0E8DCC0);
			}
		}
		// the destination's mark: a little golden spearhead, or an arrow at the edge when it is out of the strip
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
		lastMarker = mx - cx;
		lastClamped = clamped;
		// the distance under it, and the chevrons while the horse leads
		TextRenderer tr = mc.textRenderer;
		context.drawCenteredTextWithShadow(tr, text, cx, y1 + 3, 0xFFF0E6C8);
		if ((c.routeState() & 2) != 0) {
			int frame = (int) ((mc.world == null ? 0 : mc.world.getTime()) / 4 % 3);
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CaravanGearHud.FOLLOW, cx - textWidth / 2 - 13, y1 + 2, frame * 10, 0, 10, 10, 30, 10,
					(c.routeState() & 4) != 0 ? 0xFFFFE080 : 0xFFFFFFFF);
			leadFrames++;
		}
		lastText = text;
		frames++;
	}
}
