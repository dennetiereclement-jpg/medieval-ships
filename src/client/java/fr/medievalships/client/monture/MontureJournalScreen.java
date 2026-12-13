package fr.medievalships.client.monture;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.text.OrderedText;
import net.minecraft.text.Text;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.monture.MontureFiches;
import fr.medievalships.monture.Montures;
import fr.medievalships.network.MontureActionPayload;

/**
 * 1.50.0 (équipe F) : notre journal des montures. Il liste les montures que le joueur a acquises (envoyées par le serveur,
 * {@code MontureJournalPayload}) : icône, nom, description, vitesse et places ; un bouton pour l'invoquer, un pour renvoyer
 * celle qui est invoquée ; plusieurs pages s'il en a beaucoup. S'ouvre par {@code /monture} ou par la touche « Journal des
 * montures » (non attribuée par défaut, réglable dans les commandes du jeu).
 */
public class MontureJournalScreen extends Screen {
	private static final int ROW = 54, PER_PAGE_MAX = 6, WIDTH_MAX = 360;
	private static final int GOLD = 0xFFE8C46A, WHITE = 0xFFFFFFFF, GRAY = 0xFFB8B0A0, BLUE = 0xFF9FC3FF, GREEN = 0xFF8EE08E;

	/** Ce que le serveur a envoyé en dernier (gardé pour rouvrir l'écran sans attendre). */
	static List<String> owned = List.of();
	static String active = "";
	/** Combien de fois l'écran s'est ouvert (le test en jeu). */
	public static int opened;

	private int page;
	private int perPage = PER_PAGE_MAX;
	private int left, top, width2;

	public MontureJournalScreen() {
		super(Text.translatableWithFallback("screen.medievalships.journal_montures", "Journal des montures"));
	}

	/** Les données du serveur : rafraîchit l'écran s'il est ouvert. */
	static void update(List<String> ids, String act) {
		owned = List.copyOf(ids);
		active = act == null ? "" : act;
	}

	/** Les montures du joueur (le test en jeu). */
	public static List<String> owned() {
		return owned;
	}

	public static String active() {
		return active;
	}

	/** Les icônes livrées (textures/item/montures/&lt;id&gt;.png) : sans elle, une selle (revérifié à chaque ouverture). */
	private static final Map<String, Boolean> ICONS = new HashMap<>();

	static ItemStack icon(String id) {
		if (Montures.item(id) == null) {
			return new ItemStack(Items.SADDLE);
		}
		boolean present = ICONS.computeIfAbsent(id, k -> MinecraftClient.getInstance().getResourceManager()
				.getResource(MedievalShips.id("textures/item/montures/" + k + ".png")).isPresent());
		return present ? Montures.stack(id) : new ItemStack(Items.SADDLE);
	}

	@Override
	protected void init() {
		opened++;
		ICONS.clear();
		width2 = Math.min(WIDTH_MAX, this.width - 20);
		left = (this.width - width2) / 2;
		top = 34;
		perPage = Math.max(1, Math.min(PER_PAGE_MAX, (this.height - top - 40) / ROW));
		int pages = Math.max(1, (owned.size() + perPage - 1) / perPage);
		page = Math.max(0, Math.min(page, pages - 1));
		int from = page * perPage;
		for (int i = from; i < Math.min(owned.size(), from + perPage); i++) {
			String id = owned.get(i);
			int y = top + (i - from) * ROW;
			boolean isActive = id.equals(active);
			boolean available = MontureFiches.fiche(id) != null;
			ButtonWidget b = ButtonWidget.builder(
					isActive ? Text.translatableWithFallback("screen.medievalships.journal_montures.renvoyer", "Renvoyer")
							: Text.translatableWithFallback("screen.medievalships.journal_montures.invoquer", "Invoquer"),
					btn -> act(isActive ? MontureActionPayload.DISMISS : MontureActionPayload.SUMMON, id)).dimensions(left + width2 - 74, y + 15, 70, 20).build();
			b.active = available || isActive;
			addDrawableChild(b);
		}
		int by = this.height - 28;
		if (pages > 1) {
			ButtonWidget prev = ButtonWidget.builder(Text.literal("<"), btn -> turn(-1)).dimensions(left, by, 20, 20).build();
			prev.active = page > 0;
			addDrawableChild(prev);
			ButtonWidget next = ButtonWidget.builder(Text.literal(">"), btn -> turn(1)).dimensions(left + 24, by, 20, 20).build();
			next.active = page < pages - 1;
			addDrawableChild(next);
		}
		if (!active.isEmpty()) {
			addDrawableChild(ButtonWidget.builder(Text.translatableWithFallback("screen.medievalships.journal_montures.renvoyer_active", "Renvoyer la monture"),
					btn -> act(MontureActionPayload.DISMISS, active)).dimensions(left + width2 / 2 - 110, by, 130, 20).build());
		}
		addDrawableChild(ButtonWidget.builder(Text.translatableWithFallback("gui.done", "Terminé"), btn -> close())
				.dimensions(left + width2 - 74, by, 70, 20).build());
	}

	private void turn(int d) {
		page += d;
		clearAndInit();
	}

	private void act(int action, String id) {
		if (ClientPlayNetworking.canSend(MontureActionPayload.ID)) {
			ClientPlayNetworking.send(new MontureActionPayload(action, id));
		}
		if (action == MontureActionPayload.SUMMON) {
			close();
		}
	}

	/** Le serveur a renvoyé le journal : les boutons suivent. */
	void refresh() {
		clearAndInit();
	}

	@Override
	public void render(DrawContext context, int mouseX, int mouseY, float deltaTicks) {
		super.render(context, mouseX, mouseY, deltaTicks);
		context.drawCenteredTextWithShadow(this.textRenderer, this.title, this.width / 2, 12, GOLD);
		if (owned.isEmpty()) {
			Text none = Text.translatableWithFallback("screen.medievalships.journal_montures.vide",
					"Vous n'avez encore aucune monture. Utilisez l'objet d'une monture pour l'ajouter à votre journal.");
			List<OrderedText> lines = this.textRenderer.wrapLines(none, width2);
			for (int i = 0; i < lines.size(); i++) {
				context.drawCenteredTextWithShadow(this.textRenderer, lines.get(i), this.width / 2, top + 20 + i * 11, GRAY);
			}
			return;
		}
		int pages = Math.max(1, (owned.size() + perPage - 1) / perPage);
		if (pages > 1) {
			context.drawTextWithShadow(this.textRenderer, Text.literal((page + 1) + " / " + pages), left + 50, this.height - 22, GRAY);
		}
		int from = page * perPage;
		for (int i = from; i < Math.min(owned.size(), from + perPage); i++) {
			String id = owned.get(i);
			int y = top + (i - from) * ROW;
			boolean isActive = id.equals(active);
			context.fill(left, y, left + width2, y + ROW - 4, isActive ? 0x6038502A : 0x50201810);
			context.drawItem(icon(id), left + 6, y + 6);
			MontureFiche f = MontureFiches.fiche(id);
			Text name = Text.translatableWithFallback("item.medievalships.monture_" + id, Montures.name(id));
			context.drawTextWithShadow(this.textRenderer, name, left + 28, y + 4, isActive ? GREEN : WHITE);
			String given = MontureVieClient.name(id); // 1.51.0 (équipe Z) : le nom donné
			if (!given.isEmpty()) {
				context.drawTextWithShadow(this.textRenderer, Text.literal("« " + given + " »"), left + 28 + this.textRenderer.getWidth(name) + 6, y + 4, GOLD);
			}
			int textWidth = width2 - 28 - 80;
			List<OrderedText> desc = this.textRenderer.wrapLines(Text.translatableWithFallback("monture.medievalships." + id + ".description", ""), textWidth);
			for (int l = 0; l < Math.min(2, desc.size()); l++) {
				context.drawTextWithShadow(this.textRenderer, desc.get(l), left + 28, y + 15 + l * 10, GRAY);
			}
			if (f != null) {
				MontureFiche.Vitesse v = ConfigManager.server().montures.vitesse(f);
				Text stats = Text.translatableWithFallback("screen.medievalships.journal_montures.stats", "%s blocs/s · %s place(s)",
						String.format(Locale.FRANCE, "%.1f", v.course()), f.places());
				context.drawTextWithShadow(this.textRenderer, stats, left + 6, y + 37, BLUE);
				hearts(context, id, f, left + 6 + this.textRenderer.getWidth(stats) + 8, y + 37); // 1.51.0 (équipe Z) : le lien
			} else {
				context.drawTextWithShadow(this.textRenderer, Text.translatableWithFallback("screen.medievalships.journal_montures.indisponible",
						"Pas encore disponible sur ce serveur"), left + 6, y + 37, GRAY);
			}
		}
	}

	/** 1.51.0 (équipe Z) : les cinq cœurs du lien (une monture qui s'attache), le suivant à demi rempli. */
	private static void hearts(DrawContext context, String id, MontureFiche f, int x, int y) {
		MontureFiches.Entry ae = MontureFiches.animal(f);
		if (!fr.medievalships.core.monture.MontureNourriture.seLie(f) || !ConfigManager.server().montures.lien) {
			return;
		}
		float level = MontureVieClient.level(id);
		int cell = 7, texW = 28, n = fr.medievalships.core.caravan.HorseBond.MAX_HEARTS;
		int full = Math.max(0, Math.min(n, (int) Math.floor(level + 1e-4)));
		double fill = Math.max(0, Math.min(1, level - full));
		for (int i = 0; i < n; i++) {
			int cx = x + i * (cell + 1);
			if (i < full) {
				context.drawTexture(net.minecraft.client.gl.RenderPipelines.GUI_TEXTURED, fr.medievalships.client.caravan.CaravanGearHud.HEARTS, cx, y, cell, 0, cell,
						cell, texW, cell, 0xFFFFFFFF);
			} else {
				context.drawTexture(net.minecraft.client.gl.RenderPipelines.GUI_TEXTURED, fr.medievalships.client.caravan.CaravanGearHud.HEARTS, cx, y, 0, 0, cell,
						cell, texW, cell, 0xE0FFFFFF);
				int h = i == full ? (int) Math.round(fill * cell) : 0;
				if (h > 0) {
					context.drawTexture(net.minecraft.client.gl.RenderPipelines.GUI_TEXTURED, fr.medievalships.client.caravan.CaravanGearHud.HEARTS, cx,
							y + cell - h, cell, cell - h, cell, h, texW, cell, 0xA0FFFFFF);
				}
			}
		}
		journalHearts++;
		if (ae != null) {
			lastHeartsBeast = ae.fiche().id();
		}
	}

	/** 1.51.0 (équipe Z) : le test en jeu : cœurs dessinés dans le journal, la bête du dernier attelé. */
	public static int journalHearts;
	public static String lastHeartsBeast = "";

	@Override
	public boolean shouldPause() {
		return false;
	}

	/** Les ids affichés à cette page (le test en jeu). */
	public List<String> shown() {
		List<String> out = new ArrayList<>();
		int from = page * perPage;
		for (int i = from; i < Math.min(owned.size(), from + perPage); i++) {
			out.add(owned.get(i));
		}
		return out;
	}
}
