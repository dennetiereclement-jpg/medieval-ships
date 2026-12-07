package fr.medievalships.client.caravan;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.RenderTickCounter;
import net.minecraft.util.Arm;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanRoads;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.data.ConfigManager;

/**
 * The caravan's step on the driver's screen (1.42.0), discreet: three horseshoes to the right of the hotbar, lit one by
 * one from the slow step to the fast one, the ones just lit glowing for a moment at each change; an arrow while backing up.
 * Only for the driver, hidden with the HUD (F1) and by the setting {@code caravanes.gearHud}.
 *
 * <p>1.43.0: beside them, the ground's sign while it changes the pace ({@link CaravanRoads}): a paving stone on a road
 * (faster), ripples of sand on slow ground (sand, deep snow, mud...); nothing on ordinary ground. Setting
 * {@code caravanes.terrainHud}.
 */
public final class CaravanGearHud {
	public static final Identifier TEXTURE = MedievalShips.id("textures/gui/fers_caravane.png");
	/** The texture: four 10 x 10 cells (an empty shoe, a lit one, the glow, the arrow). */
	private static final int CELL = 10, TEX_W = 40, TEX_H = 10;
	/** How long the glow of a change lasts (seconds). */
	private static final double GLOW = 1.2;
	/** Frames drawn and the step shown last (the gametest). */
	public static int framesDrawn;
	public static int lastShown = Integer.MIN_VALUE;
	/** The ground's sign: two 10 x 10 cells (a road, slow ground), from tools/hud/terrain_caravane.py. */
	public static final Identifier TERRAIN = MedievalShips.id("textures/gui/terrain_caravane.png");
	/** The ground's sign shown last (1 road, -1 slow ground, 0 none) and the frames it was drawn (the gametest). */
	public static int lastTerrain;
	public static int terrainFrames;

	private CaravanGearHud() {
	}

	public static void render(DrawContext context, RenderTickCounter tickCounter) {
		MinecraftClient mc = MinecraftClient.getInstance();
		CaravanSettings s = ConfigManager.server().caravanes;
		if (!s.gearHud || mc.player == null || mc.options.hudHidden || mc.player.isSpectator()
				|| !(mc.player.getVehicle() instanceof CaravanEntity c) || !c.isDriver(mc.player)) {
			return;
		}
		int gear = c.gear();
		double age = c.reactionAge(tickCounter.getTickProgress(false)) / 20.0;
		double glow = age < GLOW ? 1 - age / GLOW : 0;
		int x = context.getScaledWindowWidth() / 2 + 91 + 8;
		if (mc.player.getMainArm() == Arm.LEFT && !mc.player.getOffHandStack().isEmpty()) {
			x += 30; // the off hand's slot is on this side
		}
		int y = context.getScaledWindowHeight() - 16;
		for (int i = 0; i < 3; i++) {
			boolean on = gear >= i + 1;
			int cx = x + i * (CELL + 1);
			if (on && glow > 0 && i + 1 == gear) {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, cx, y, 2 * CELL, 0, CELL, CELL, TEX_W, TEX_H, argb(glow));
			}
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, cx, y, on ? CELL : 0, 0, CELL, CELL, TEX_W, TEX_H, on ? 0xFFFFFFFF : 0xC0FFFFFF);
		}
		if (gear == CaravanGears.REVERSE) {
			int cx = x + 3 * (CELL + 1);
			if (glow > 0) {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, cx, y, 2 * CELL, 0, CELL, CELL, TEX_W, TEX_H, argb(glow));
			}
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TEXTURE, cx, y, 3 * CELL, 0, CELL, CELL, TEX_W, TEX_H, 0xFFFFFFFF);
		}
		// the ground's sign, after the arrow's place
		int sign = s.terrainHud ? CaravanRoads.indicator(c.groundSpeedFactor()) : 0;
		if (sign != 0) {
			int cx = x + 4 * (CELL + 1) + 2;
			context.drawTexture(RenderPipelines.GUI_TEXTURED, TERRAIN, cx, y, sign > 0 ? 0 : CELL, 0, CELL, CELL, 2 * CELL, TEX_H, 0xE0FFFFFF);
			terrainFrames++;
		}
		lastTerrain = sign;
		framesDrawn++;
		lastShown = gear;
	}

	private static int argb(double alpha) {
		return ((int) (Math.max(0, Math.min(1, alpha)) * 255) << 24) | 0xFFFFFF;
	}
}
