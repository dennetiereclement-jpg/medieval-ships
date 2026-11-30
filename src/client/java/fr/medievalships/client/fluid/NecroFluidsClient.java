package fr.medievalships.client.fluid;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.render.fluid.v1.FluidRenderHandlerRegistry;
import net.fabricmc.fabric.api.client.render.fluid.v1.SimpleFluidRenderHandler;
import net.fabricmc.fabric.api.client.rendering.v1.BlockRenderLayerMap;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.MappingResolver;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.BlockRenderLayer;
import net.minecraft.client.render.Camera;
import net.minecraft.client.render.RenderTickCounter;
import net.minecraft.client.render.fog.FogModifier;
import net.minecraft.client.render.fog.FogRenderer;
import net.minecraft.client.render.fog.WaterFogModifier;
import net.minecraft.fluid.FluidState;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.NecroFluidKind;
import fr.medievalships.core.NecroFluidSettings;
import fr.medievalships.fluid.FluidConfigPayload;
import fr.medievalships.fluid.NecroFluidContact;
import fr.medievalships.fluid.NecroFluid;
import fr.medievalships.fluid.NecroFluids;

/**
 * The client side of the necromantic liquids (1.36.0):
 * <ul>
 * <li>their drawing: Fabric API's fluid render handler ({@link SimpleFluidRenderHandler} with the liquid's own animated
 * textures {@code medievalships:block/<id>_still} and {@code _flow}, untinted), the path the vanilla chunk builder and
 * Sodium's both take, in the translucent layer (the textures carry their own opacity: blood the most opaque);</li>
 * <li>the view from inside: a fog of the liquid's colour closing in within a few blocks ({@link NecroFogModifier}, put in
 * the game's list of fog modifiers before the water's) and a coloured veil over the screen (a HUD element after the
 * vanilla overlays: not drawn for a spectator, like vanilla's underwater overlay, nor with the HUD hidden);</li>
 * <li>the server's particles / sounds switches ({@link FluidConfigPayload}), forgotten on leaving;</li>
 * <li>the liquid's physics for this client's own player (braked, slow sinking, swimming up), at the end of each client tick
 * ({@link NecroFluidContact#moveOwnBody}).</li>
 * </ul>
 * The water's handler, mixins and fog changes of the dry rooms ({@code DryWater*}, {@code FluidRendererMixin},
 * {@code FogRendererMixin}, {@code WaterFogModifierMixin}) only concern the water tag: these liquids never meet them.
 */
public final class NecroFluidsClient {
	private static boolean fogInstalled;

	private NecroFluidsClient() {
	}

	public static void init() {
		for (NecroFluidKind kind : NecroFluidKind.values()) {
			NecroFluid still = NecroFluids.still(kind), flowing = NecroFluids.flowing(kind);
			FluidRenderHandlerRegistry.INSTANCE.register(still, flowing, new SimpleFluidRenderHandler(
					MedievalShips.id("block/" + kind.id() + "_still"), MedievalShips.id("block/" + kind.id() + "_flow")));
			BlockRenderLayerMap.putFluids(BlockRenderLayer.TRANSLUCENT, still, flowing);
		}
		installFog();
		HudElementRegistry.attachElementAfter(VanillaHudElements.MISC_OVERLAYS, MedievalShips.id("liquid_veil"), NecroFluidsClient::renderVeil);
		ClientPlayNetworking.registerGlobalReceiver(FluidConfigPayload.ID, (payload, context) -> NecroFluids.receiveClientFlags(payload.flags()));
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> NecroFluids.receiveClientFlags(NecroFluidSettings.ALL_CLIENT_FLAGS));
		// the liquid's physics for the player this client moves (and what they ride and steer), after their whole tick
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			if (client.player == null || client.world == null || client.isPaused()) {
				return;
			}
			NecroFluidContact.moveOwnBody(client.world, client.player);
			net.minecraft.entity.Entity vehicle = client.player.getVehicle();
			if (vehicle != null && vehicle.getControllingPassenger() == client.player) {
				NecroFluidContact.moveOwnBody(client.world, vehicle);
			}
		});
	}

	/** Is the fog of the liquids in the game's list of fog modifiers? (tests) */
	public static boolean fogInstalled() {
		return fogInstalled;
	}

	/**
	 * Puts {@link NecroFogModifier} in {@code FogRenderer.FOG_MODIFIERS} (a static list the renderer walks each frame, the
	 * first modifier that applies setting the distances and the colour), before the water's: after lava, powder snow,
	 * blindness and darkness, so that those still win. Found by reflection through Fabric Loader's mapping resolver, so a
	 * change in a later version only costs the fog (logged), never the game.
	 */
	@SuppressWarnings("unchecked")
	private static void installFog() {
		try {
			MappingResolver r = FabricLoader.getInstance().getMappingResolver();
			String name = r.mapFieldName("intermediary", "net.minecraft.class_758", "field_60586", "Ljava/util/List;");
			Field f = FogRenderer.class.getDeclaredField(name);
			f.setAccessible(true);
			List<FogModifier> list = (List<FogModifier>) f.get(null);
			for (FogModifier m : list) {
				if (m instanceof NecroFogModifier) {
					fogInstalled = true;
					return;
				}
			}
			int at = list.size() > 0 ? list.size() - 1 : 0;
			for (int i = 0; i < list.size(); i++) {
				if (list.get(i) instanceof WaterFogModifier) {
					at = i;
					break;
				}
			}
			try {
				list.add(at, new NecroFogModifier());
			} catch (UnsupportedOperationException immutable) {
				List<FogModifier> copy = new ArrayList<>(list);
				copy.add(at, new NecroFogModifier());
				f.set(null, copy);
			}
			fogInstalled = true;
		} catch (ReflectiveOperationException | RuntimeException e) {
			MedievalShips.LOGGER.warn("Necromantic liquids: no fog of their own under the surface (fog renderer not found)", e);
		}
	}

	/** The liquid the camera is in (under its surface), or null. */
	public static NecroFluidKind cameraKind() {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.world == null || mc.gameRenderer == null) {
			return null;
		}
		Camera camera = mc.gameRenderer.getCamera();
		if (camera == null || !camera.isReady()) {
			return null;
		}
		Vec3d p = camera.getCameraPos();
		BlockPos pos = BlockPos.ofFloored(p);
		FluidState fluid = mc.world.getFluidState(pos);
		if (!(fluid.getFluid() instanceof NecroFluid necro) || p.y > pos.getY() + fluid.getHeight(mc.world, pos)) {
			return null;
		}
		return necro.kind();
	}

	/** The veil over the screen while the camera is in a liquid (not for a spectator, nor with the HUD hidden). */
	private static void renderVeil(DrawContext context, RenderTickCounter tickCounter) {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.options.hudHidden || mc.player == null || mc.player.isSpectator()) {
			return;
		}
		NecroFluidKind kind = cameraKind();
		if (kind != null) {
			context.fill(0, 0, context.getScaledWindowWidth(), context.getScaledWindowHeight(), kind.veilArgb());
		}
	}
}
