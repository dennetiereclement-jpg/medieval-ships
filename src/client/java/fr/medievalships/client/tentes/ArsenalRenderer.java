package fr.medievalships.client.tentes;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.render.item.ItemRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.Item;
import net.minecraft.item.ItemDisplayContext;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.RotationAxis;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.core.NecroSettings;
import fr.medievalships.core.TenteSpec;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.core.TentesSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.tent.TentCollisions;

/**
 * Draws the REAL items of the war tents' item slots (1.41.0, the arsenal's racks: {@code "items"} of the descriptor), each
 * category with the server's item ids ({@link #receive}: {@code "tentes": {"arsenalItems"}} of the server's config, the
 * vanilla defaults until it is received or in solo with the defaults), the slots of a category taking its items in turn.
 * In the decoration's own frame (turned with its facing), at the slot's place, turned (yaw, pitch, roll) and scaled as the
 * descriptor says, as an item frame draws its item ({@link ItemDisplayContext#FIXED}), lit by the world. Within the
 * battlefield's detail distance only; an id unknown to this client (a mod it does not have) is skipped for the next one,
 * and a category without any known item falls back to a vanilla one.
 */
public final class ArsenalRenderer {
	/** The server's item lists (category -> ids); empty: the defaults. */
	private static volatile Map<String, List<String>> server = Map.of();
	/** The items of each category, resolved once per list received. */
	private static final Map<String, List<Item>> RESOLVED = new HashMap<>();
	/** Items drawn since start-up, and in the last frame (tests). */
	public static long itemsDrawn;
	public static int lastFrame;

	private ArsenalRenderer() {
	}

	/** The server's lists (render thread or network thread: resolved again on the next frame). */
	public static void receive(Map<String, List<String>> arsenal) {
		server = Map.copyOf(arsenal);
		synchronized (RESOLVED) {
			RESOLVED.clear();
		}
	}

	/** Back to the defaults (disconnect). */
	public static void clear() {
		receive(Map.of());
	}

	/** The items of a category on this client (known ids of the server's list, else of the defaults, else a vanilla fallback). */
	public static List<Item> items(String category) {
		synchronized (RESOLVED) {
			return RESOLVED.computeIfAbsent(category, c -> {
				List<Item> out = new ArrayList<>();
				for (String s : TentesSettings.itemsFor(server, c)) {
					Identifier id = Identifier.tryParse(s);
					if (id != null && Registries.ITEM.containsId(id)) {
						Item it = Registries.ITEM.get(id);
						if (it != Items.AIR) {
							out.add(it);
						}
					}
				}
				if (out.isEmpty()) {
					for (String s : TentesSettings.itemsFor(Map.of(), c)) {
						Identifier id = Identifier.tryParse(s);
						if (id != null && Registries.ITEM.containsId(id) && Registries.ITEM.get(id) != Items.AIR) {
							out.add(Registries.ITEM.get(id));
						}
					}
				}
				if (out.isEmpty()) {
					out.add(c.startsWith("armure") ? Items.IRON_CHESTPLATE : c.equals("bouclier") ? Items.SHIELD : c.equals("arc") ? Items.BOW
							: c.equals("arbalete") || c.equals("fusil") ? Items.CROSSBOW : c.equals("lance") ? Items.TRIDENT : Items.IRON_SWORD);
				}
				return List.copyOf(out);
			});
		}
	}

	/** World rendering (before the entities): the items of the tents near the camera. */
	public static void render(WorldRenderContext context) {
		MinecraftClient mc = MinecraftClient.getInstance();
		lastFrame = 0;
		if (mc.world == null || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null || !TentCollisions.any(mc.world)) {
			return;
		}
		NecroSettings s = ConfigManager.server().bataille;
		double range = Math.max(8, s.detailDistance);
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		MatrixStack matrices = context.matrices();
		Box area = new Box(cam.x - range - 12, cam.y - range - 12, cam.z - range - 12, cam.x + range + 12, cam.y + range + 12, cam.z + range + 12);
		for (TentCollisions.Placed p : TentCollisions.nearby(mc.world, area)) {
			if (!TenteTypes.contains(p.type())) {
				continue;
			}
			List<TenteSpec.ItemSlot> slots = TenteTypes.spec(p.type()).items();
			if (slots.isEmpty() || p.extent().squaredMagnitude(cam) > range * range) {
				continue;
			}
			BlockPos a = p.pos();
			Map<String, Integer> turn = new HashMap<>();
			matrices.push();
			matrices.translate(a.getX() + 0.5 - cam.x, a.getY() - cam.y, a.getZ() + 0.5 - cam.z);
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-90f * p.quarter()));
			for (int i = 0; i < slots.size(); i++) {
				TenteSpec.ItemSlot slot = slots.get(i);
				List<Item> items = items(slot.category());
				int k = turn.merge(slot.category(), 1, Integer::sum) - 1;
				ItemStack stack = new ItemStack(items.get(k % items.size()));
				double[] w = slot.turned(p.quarter());
				int light = WorldRenderer.getLightmapCoordinates(mc.world, BlockPos.ofFloored(a.getX() + 0.5 + w[0], a.getY() + w[1], a.getZ() + 0.5 + w[2]));
				ItemRenderState state = new ItemRenderState();
				mc.getItemModelManager().clearAndUpdate(state, stack, ItemDisplayContext.FIXED, mc.world, null, (int) a.asLong() + i);
				if (state.isEmpty()) {
					continue;
				}
				matrices.push();
				matrices.translate(slot.x(), slot.y(), slot.z());
				matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(slot.ry()));
				matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(slot.rx()));
				matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(slot.rz()));
				matrices.scale(slot.sx(), slot.sy(), slot.sz());
				state.render(matrices, context.commandQueue(), light, OverlayTexture.DEFAULT_UV, 0);
				matrices.pop();
				itemsDrawn++;
				lastFrame++;
			}
			matrices.pop();
		}
	}
}
