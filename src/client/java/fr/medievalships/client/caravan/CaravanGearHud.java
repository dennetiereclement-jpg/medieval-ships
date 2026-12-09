package fr.medievalships.client.caravan;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.RenderTickCounter;
import net.minecraft.util.Arm;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.caravan.CaravanCargoRules;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanRoads;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpurs;
import fr.medievalships.data.ConfigManager;

/**
 * The caravan's step on the driver's screen (1.42.0), discreet: three horseshoes to the right of the hotbar, lit one by
 * one from the slow step to the fast one, the ones just lit glowing for a moment at each change; an arrow while backing up.
 * Only for the driver, hidden with the HUD (F1) and by the setting {@code caravanes.gearHud}.
 *
 * <p>1.43.0: beside them, the ground's sign while it changes the pace ({@link CaravanRoads}): a paving stone on a road
 * (faster), ripples of sand on slow ground (sand, deep snow, mud...); nothing on ordinary ground. Setting
 * {@code caravanes.terrainHud}.
 *
 * <p>1.44.0: when the horse follows the road by itself, two light chevrons climb along the road's sign; under the
 * horseshoes, the spurs' rowels ({@link #renderSpurs}): full when ready, hollow when spent, the one coming back filling up
 * from the bottom, a flash when one is given or comes back, the hollow ones blinking red when the horse refuses; dimmed below
 * the gallop (they only work there).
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
	/** 1.44.0: the chevrons climbing along the road's sign (three 10 x 10 frames) and the spurs' rowels (three 7 x 7 cells). */
	public static final Identifier FOLLOW = MedievalShips.id("textures/gui/suivi_route_caravane.png");
	public static final Identifier SPURS = MedievalShips.id("textures/gui/eperons_caravane.png");
	/** 1.44.0, the gametest: frames with the road followed shown, with the spurs drawn, and the spurs ready shown last. */
	public static int followFrames, spurFrames;
	public static int lastSpursShown = -1;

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
			if (sign > 0 && c.followingRoad()) {
				// 1.44.0: the horse follows the road by itself: the chevrons climb along the paving stone
				int frame = (int) ((mc.world == null ? 0 : mc.world.getTime()) / 4 % 3);
				context.drawTexture(RenderPipelines.GUI_TEXTURED, FOLLOW, cx, y, frame * CELL, 0, CELL, CELL, 3 * CELL, TEX_H, 0xFFFFFFFF);
				followFrames++;
			}
		}
		lastTerrain = sign;
		framesDrawn++;
		lastShown = gear;
		renderSpurs(context, c, x, context.getScaledWindowHeight() - 7, tickCounter.getTickProgress(false));
		renderBond(context, c, x, context.getScaledWindowHeight() - 7, tickCounter.getTickProgress(false), s); // 1.46.0
		renderCargo147(context, mc, c, x, y, s); // 1.47.0 B: beasts tied behind
	}

	/**
	 * 1.44.0: the spurs' rowels in a row under the horseshoes (7 x 7, 8 apart): full when ready, hollow when spent, the one
	 * coming back filling up from the bottom; the one just given (or come back) flashes; the hollow ones blink red when the
	 * horse refuses; dimmed below the gallop. Nothing when the server has no spurs.
	 */
	private static void renderSpurs(DrawContext context, CaravanEntity c, int x, int y, float tickDelta) {
		int max = c.spursMax(), ready = Math.min(c.spursReady(), max);
		if (max <= 0) {
			return;
		}
		int spur = 7, texW = 21;
		boolean gallop = c.gear() == CaravanGears.FAST;
		int alpha = gallop ? 0xFF : 0x90;
		double age = c.spurAge(tickDelta) / 20.0;
		boolean refused = c.spurEvent() == CaravanSpurs.Event.REFUSE && age < 1.0;
		boolean blink = refused && ((int) (age * 8) & 1) == 0;
		for (int i = 0; i < max; i++) {
			int cx = x + i * (spur + 1);
			if (i < ready) {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, SPURS, cx, y, spur, 0, spur, spur, texW, spur, alpha << 24 | 0xFFFFFF);
			} else {
				int tint = blink ? 0xFFFF5040 : alpha << 24 | 0xFFFFFF;
				context.drawTexture(RenderPipelines.GUI_TEXTURED, SPURS, cx, y, 0, 0, spur, spur, texW, spur, tint);
				if (i == ready) {
					// the one coming back fills up from the bottom
					int h = Math.round(Math.max(0, Math.min(1, c.spurCharge())) * spur);
					if (h > 0) {
						context.drawTexture(RenderPipelines.GUI_TEXTURED, SPURS, cx, y + spur - h, spur, spur - h, spur, h, texW, spur, 0xB0FFFFFF);
					}
				}
			}
		}
		if (c.spurEvent() == CaravanSpurs.Event.SPUR && age < 0.6 && ready < max) {
			// the rowel just spent flashes as it empties
			int cx = x + ready * (spur + 1);
			context.drawTexture(RenderPipelines.GUI_TEXTURED, SPURS, cx, y, 2 * spur, 0, spur, spur, texW, spur, argb(1 - age / 0.6));
		}
		spurFrames++;
		lastSpursShown = ready;
	}

	// ---- 1.46.0: the bond's hearts and the golden meal's bonus spur (team A, the companion horse)
	/** Four 7 x 7 cells: an empty heart, a full one, the flash of one just filled, the golden rowel (tools/hud/coeurs_caravane.py). */
	public static final Identifier HEARTS = MedievalShips.id("textures/gui/coeurs_caravane.png");
	/** How long a heart just filled flashes (seconds). */
	private static final double HEART_FLASH = 1.4;
	/** The gametest: frames with the hearts drawn, the hearts shown last, frames with the golden spur, a heart's flash. */
	public static int heartFrames, bonusSpurFrames, heartFlashFrames;
	public static int lastHeartsShown = -1;

	/**
	 * 1.46.0: after the rowels, the golden one of a golden meal (spent first), then the bond's five hearts (setting
	 * {@code caravanes.bondHud}): full when gained, the next one filling up from the bottom; the one just gained hops and
	 * flashes. Above the horseshoes when the row would leave the screen.
	 */
	private static void renderBond(DrawContext context, CaravanEntity c, int x, int y, float tickDelta, CaravanSettings s) {
		int cell = 7, texW = 28, n = fr.medievalships.core.caravan.HorseBond.MAX_HEARTS;
		int max = Math.max(0, c.spursMax());
		int after = x + max * (cell + 1);
		if (max > 0 && c.spursBonus() > 0) {
			int alpha = c.gear() == CaravanGears.FAST ? 0xFF : 0x90;
			context.drawTexture(RenderPipelines.GUI_TEXTURED, HEARTS, after, y, 3 * cell, 0, cell, cell, texW, cell, alpha << 24 | 0xFFFFFF);
			after += cell + 1;
			bonusSpurFrames++;
		}
		if (!s.bondHud) {
			return;
		}
		int hx = after + (max > 0 ? 3 : 0), hy = y;
		if (hx + n * (cell + 1) > context.getScaledWindowWidth() - 2) {
			hx = x;
			hy = y - 18;
		}
		int hearts = c.bondHearts();
		double fill = Math.max(0, Math.min(1, c.bondLevel() - hearts));
		double flash = c.heartAge(tickDelta) / 20.0;
		for (int i = 0; i < n; i++) {
			int cx = hx + i * (cell + 1);
			boolean newest = i == hearts - 1 && flash < HEART_FLASH;
			if (i < hearts) {
				int hop = newest ? (int) Math.round(2 * Math.sin(Math.PI * Math.min(1, flash / 0.5))) : 0;
				context.drawTexture(RenderPipelines.GUI_TEXTURED, HEARTS, cx, hy - hop, cell, 0, cell, cell, texW, cell, 0xFFFFFFFF);
				if (newest) {
					context.drawTexture(RenderPipelines.GUI_TEXTURED, HEARTS, cx, hy - hop, 2 * cell, 0, cell, cell, texW, cell, argb(1 - flash / HEART_FLASH));
					heartFlashFrames++;
				}
			} else {
				context.drawTexture(RenderPipelines.GUI_TEXTURED, HEARTS, cx, hy, 0, 0, cell, cell, texW, cell, 0xE0FFFFFF);
				if (i == hearts) {
					int h = (int) Math.round(fill * cell);
					if (h > 0) {
						context.drawTexture(RenderPipelines.GUI_TEXTURED, HEARTS, cx, hy + cell - h, cell, cell - h, cell, h, texW, cell, 0xA0FFFFFF);
					}
				}
			}
		}
		heartFrames++;
		lastHeartsShown = hearts;
	}

	// ---- 1.47.0 (team B): beasts tied behind
	public static final Identifier CARGO = MedievalShips.id("textures/gui/laisse_caravane.png");
	/** The counts written next to the lead (never made while drawing). */
	private static final String[] COUNTS = {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15"};
	/** Gametest: frames the beasts' sign was drawn, the beasts it showed last, the padlocks drawn last. */
	public static int cargoFrames, lastCargoShown, lastLocksShown;

	/**
	 * 1.47.0: beasts tied behind: a coil of lead and their number above the horseshoes; a padlock on the horseshoes over the
	 * step they allow ({@code leashedMaxTier}). Nothing without beasts or with {@code cargoHud} off.
	 */
	private static void renderCargo147(DrawContext context, MinecraftClient mc, CaravanEntity c, int x, int y, CaravanSettings s) {
		int packed = c.cargoPacked();
		int tied = CaravanCargoRules.tied(packed);
		if (!s.cargoHud || tied == 0) {
			lastCargoShown = 0;
			lastLocksShown = 0;
			return;
		}
		int iy = y - CELL - 1;
		context.drawTexture(RenderPipelines.GUI_TEXTURED, CARGO, x, iy, 0, 0, CELL, CELL, 2 * CELL, TEX_H, 0xF0FFFFFF);
		context.drawTextWithShadow(mc.textRenderer, COUNTS[Math.min(15, tied)], x + CELL + 2, iy + 1, 0xFFFFFFFF);
		int tier = CaravanCargoRules.tier(packed), locks = 0;
		for (int i = Math.max(0, tier); i < 3 && tier > 0; i++) {
			context.drawTexture(RenderPipelines.GUI_TEXTURED, CARGO, x + i * (CELL + 1), y, CELL, 0, CELL, CELL, 2 * CELL, TEX_H, 0xC8FFFFFF);
			locks++;
		}
		cargoFrames++;
		lastCargoShown = tied;
		lastLocksShown = locks;
	}

	private static int argb(double alpha) {
		return ((int) (Math.max(0, Math.min(1, alpha)) * 255) << 24) | 0xFFFFFF;
	}
}
