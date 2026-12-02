package fr.medievalships.client;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderContext;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.client.render.NecroRenderer;
import fr.medievalships.core.TentType;
import fr.medievalships.tent.TentItem;

/**
 * The placement preview of a battlefield decoration (1.39.0), like the wrecks' ({@link WreckPreview}): while the local player
 * holds a battlefield item and aims at a block, a translucent ghost of the decoration is drawn where a right click would put
 * it, its front towards the player, green when it fits and red when it does not (the server's own check,
 * {@link TentItem#placementProblem}, run on the client's world: free extent, ground, and the model there at all), with the
 * reason in the action bar. Recomputed when the aimed block or the facing changes, and twice a second. Client only; nothing
 * is sent to the server.
 */
public final class BataillePreview {
	public record State(TentType type, BlockPos pos, int quarter, @Nullable String problem) {
	}

	public static final int FITS_COLOR = 0x7059FF6A, BLOCKED_COLOR = 0x70FF3B3B;
	private static final int REFRESH_TICKS = 10;
	@Nullable
	private static volatile State current;
	private static String lastKey = "";
	private static int age;
	private static String shown = "";

	private BataillePreview() {
	}

	/** The preview being shown, or null. */
	@Nullable
	public static State current() {
		return current;
	}

	/** Client tick: where would the held decoration stand? */
	public static void tick(MinecraftClient client) {
		ClientPlayerEntity player = client.player;
		ClientWorld world = client.world;
		ItemStack held = player == null ? ItemStack.EMPTY : player.getMainHandStack();
		if (world == null || player == null || player.isSpectator() || !(held.getItem() instanceof TentItem item) || !item.tentType().isBataille()
				|| !(client.crosshairTarget instanceof BlockHitResult hit) || hit.getType() != HitResult.Type.BLOCK) {
			clear();
			return;
		}
		TentType type = item.tentType();
		BlockPos pos = hit.getBlockPos();
		BlockState aimed = world.getBlockState(pos);
		if (!aimed.isReplaceable()) {
			pos = pos.offset(hit.getSide());
		}
		Direction facing = player.getHorizontalFacing().getOpposite();
		int quarter = facing.getHorizontalQuarterTurns();
		String key = type.id() + ":" + pos.asLong() + ":" + quarter;
		if (key.equals(lastKey) && ++age < REFRESH_TICKS && current != null) {
			return;
		}
		lastKey = key;
		age = 0;
		String problem = TentItem.placementProblem(world, pos, type, quarter);
		current = new State(type, pos.toImmutable(), quarter, problem);
		String name = type.frenchName();
		String message = problem == null ? "Clic droit : poser " + name + " ici" : problem;
		if (!message.equals(shown)) {
			shown = message;
			client.inGameHud.setOverlayMessage(Text.literal(message).formatted(problem == null ? Formatting.GREEN : Formatting.RED), false);
		}
	}

	private static void clear() {
		current = null;
		lastKey = "";
		shown = "";
	}

	/** World rendering (before the entities): the translucent decoration. */
	public static void render(WorldRenderContext context) {
		State s = current;
		MinecraftClient mc = MinecraftClient.getInstance();
		if (s == null || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return;
		}
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		if (cam.squaredDistanceTo(s.pos().getX() + 0.5, s.pos().getY(), s.pos().getZ() + 0.5) > 96 * 96) {
			return;
		}
		MatrixStack matrices = context.matrices();
		matrices.push();
		matrices.translate(s.pos().getX() - cam.x, s.pos().getY() - cam.y, s.pos().getZ() - cam.z);
		NecroRenderer.renderPreview(matrices, context.commandQueue(), s.type(), s.quarter(), s.problem() == null ? FITS_COLOR : BLOCKED_COLOR);
		matrices.pop();
	}
}
