package fr.medievalships.client.monture;

import java.util.LinkedHashMap;
import java.util.Map;

import org.lwjgl.glfw.GLFW;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.resource.v1.ResourceLoader;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.resource.ResourceType;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.caravan.CaravanAmbianceClient;
import fr.medievalships.client.render.MontureModels;
import fr.medievalships.client.render.MontureRenderer;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;
import fr.medievalships.monture.Montures;
import fr.medievalships.network.MontureActionPayload;
import fr.medievalships.network.MontureFichesPayload;
import fr.medievalships.network.MontureJournalPayload;

/**
 * 1.50.0 (équipe F) : le côté client des montures : leur dessin, leurs modèles (relus à F3+T), les fiches et le journal
 * reçus du serveur, la touche du journal, les sons de fiche et la fumée.
 */
public final class MonturesClientInit implements ClientModInitializer {
	/** La touche « Journal des montures » (non attribuée par défaut). */
	public static KeyBinding journalKey;
	/** Les fiches reçues du serveur (le test en jeu). */
	public static int fichesReceived;

	@Override
	public void onInitializeClient() {
		EntityRendererRegistry.register(Montures.ENTITY, MontureRenderer::new);
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("monture_models"),
				fr.medievalships.client.render.LoadStats.timed("montures", manager -> MontureModels.clear()));
		MontureEntity.clientTicker = MontureClientFx::tick;

		// les fiches du serveur (un serveur dédié, un datapack) remplacent celles lues dans les mods
		ClientPlayNetworking.registerGlobalReceiver(MontureFichesPayload.ID, (payload, context) -> {
			Map<String, String> texts = new LinkedHashMap<>();
			for (int i = 0; i < Math.min(payload.ids().size(), payload.jsons().size()); i++) {
				texts.put(payload.ids().get(i), payload.jsons().get(i));
			}
			MinecraftClient client = context.client();
			client.execute(() -> {
				fichesReceived++;
				// en solo, le serveur intégré a déjà lu ces fiches dans le même registre : rien à refaire
				if (!client.isIntegratedServerRunning()) {
					MontureFiches.replace(texts, "serveur");
					MontureModels.clear();
				}
			});
		});
		ClientPlayNetworking.registerGlobalReceiver(MontureJournalPayload.ID, (payload, context) -> {
			MinecraftClient client = context.client();
			client.execute(() -> {
				MontureJournalScreen.update(payload.owned(), payload.active());
				if (client.currentScreen instanceof MontureJournalScreen s) {
					s.refresh();
				} else if (payload.open()) {
					client.setScreen(new MontureJournalScreen());
				}
			});
		});

		KeyBinding.Category category = CaravanAmbianceClient.whistleKey != null ? CaravanAmbianceClient.whistleKey.getCategory()
				: KeyBinding.Category.create(MedievalShips.id("montures"));
		journalKey = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.medievalships.journal_montures", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_UNKNOWN, category));
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			while (journalKey.wasPressed()) {
				if (client.player != null && client.currentScreen == null && ClientPlayNetworking.canSend(MontureActionPayload.ID)) {
					ClientPlayNetworking.send(new MontureActionPayload(MontureActionPayload.OPEN, ""));
				}
			}
		});
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
			MontureClientFx.clear();
			MontureJournalScreen.update(java.util.List.of(), "");
			MontureModels.clear();
			// de retour aux fiches des mods après un serveur distant (en solo, le serveur intégré relit les siennes)
			if (!client.isIntegratedServerRunning() && client.getServer() == null) {
				MontureFiches.replace(MontureFiches.scanMods(), "mods");
			}
		});
		MontureVieClient.init(); // 1.51.0 (équipe Z) : les réactions, les voix, la caresse, le HUD, les liens
	}
}
