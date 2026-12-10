package fr.medievalships.client.render;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.entity.Entity;
import net.minecraft.text.Text;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.data.ConfigManager;

/**
 * What the renderer shows of the driver's words to his horse (1.44.0, client): the same parchment bubble as his words at a
 * change of step (which go first), with the words drawn on the server ({@link CaravanEntity#chatterLine}), in the reader's
 * language; and the horse's answer mixed into its gait ({@link fr.medievalships.core.caravan.HorseGait#answer}).
 */
public final class CaravanChatterView {
	/** How long the words stay (seconds), the last part fading. */
	public static final double SECONDS = CaravanChatter.TALK_TICKS / 20.0, FADE = 0.4;
	/** Bubbles of words drawn (the gametest). */
	public static int wordsShown;

	private CaravanChatterView() {
	}

	/** The driver's words over his head this frame, when he is talking to his horse and the bubble is free. */
	static void bubble(CaravanEntity entity, CaravanRenderer.State state, TextRenderer font, float tickProgress) {
		CaravanSettings s = ConfigManager.server().caravanes;
		if (!s.speechBubbles || !state.animate || state.spec == null) {
			return;
		}
		CaravanChatter.Line line = entity.chatterLine();
		long start = entity.chatterStart();
		if (!line.words() || start < 0) { // 1.46.0: the words in context too
			return;
		}
		double age = (entity.getEntityWorld().getTime() - start + tickProgress) / 20.0;
		if (age < 0 || age >= SECONDS) {
			return;
		}
		Entity driver = entity.driver();
		MinecraftClient mc = MinecraftClient.getInstance();
		if (driver != null && driver == mc.player && mc.options.getPerspective().isFirstPerson()) {
			return;
		}
		String key = line.phraseKey();
		// 1.46.0: a named horse called by its name (« Tout doux, %s… »)
		Text words = line.situation() == CaravanChatter.Situation.NAME ? Text.translatable(key, horseName(entity)) : Text.translatable(key);
		state.bubble = words.asOrderedText();
		state.bubbleWidth = font.getWidth(state.bubble);
		state.bubbleAlpha = (float) Math.max(0, Math.min(1, (SECONDS - age) / FADE));
		state.bubbleScale = (float) (age < 0.12 ? 0.6 + 0.45 * age / 0.12 : age < 0.2 ? 1.05 - 0.05 * (age - 0.12) / 0.08 : 1.0);
		CaravanSpec spec = state.spec;
		CaravanSpec.Seat seat = spec.seat(CaravanSpec.DRIVER);
		double roof = 0;
		for (double[] b : spec.boxes()) {
			roof = Math.max(roof, b[4]);
		}
		state.bubblePos[0] = seat.x();
		state.bubblePos[1] = Math.max(seat.y() + 1.75, roof + 0.45) + 0.06 * age / SECONDS;
		state.bubblePos[2] = seat.z();
		double[] camp149 = entity.bivouac149().bubbleLocal(entity); // 1.49.0 (équipe B): at the camp, over the cocher by the fire
		if (camp149 != null) {
			state.bubblePos[0] = camp149[0];
			state.bubblePos[1] = camp149[1] + 0.06 * age / SECONDS;
			state.bubblePos[2] = camp149[2];
		}
		CaravanRenderer.lastBubble = key;
		wordsShown++;
	}

	/** 1.46.0: the horse's name the driver calls it by ("mon beau" when it has none). */
	public static Text horseName(CaravanEntity entity) {
		String n = entity.spokenName();
		return n == null || n.isBlank() ? Text.translatable("medievalships.caravane.cocher.situation.nom.defaut") : Text.literal(n);
	}

	/** The horse answers its driver (an ear turned back, a snort, a soft neigh): the animation chosen, null for none. */
	public static String answer(CaravanEntity entity, int kind) {
		CaravanAnim a = CaravanAnim.of(entity);
		return a.gait == null ? null : a.gait.answer(kind);
	}
}
