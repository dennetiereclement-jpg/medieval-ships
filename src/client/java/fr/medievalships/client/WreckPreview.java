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

import fr.medievalships.client.render.WreckRenderer;
import fr.medievalships.core.TentType;
import fr.medievalships.tent.TentItem;
import fr.medievalships.wreck.WreckPlacement;

/**
 * The placement preview of a wreck (1.38.0): while the local player holds a wreck's item and aims at a block, a translucent
 * ghost of the whole wreck is drawn where a right click would lay it, its bow towards the player, green when it fits and
 * red when it does not (the same check as the server's, {@link WreckPlacement}, run on the client's world), with the reason
 * in the action bar. Recomputed when the aimed block or the facing changes, and twice a second (the world may change).
 */
public final class WreckPreview {
	public record State(TentType type, BlockPos pos, int quarter, @Nullable String problem) {
	}

	public static final int FITS_COLOR = 0x7059FF6A, BLOCKED_COLOR = 0x70FF3B3B;
	private static final int REFRESH_TICKS = 10;
	@Nullable
	private static volatile State current;
	private static String lastKey = "";
	private static int age;
	private static String shown = "";

	private WreckPreview() {
	}

	/** The preview being shown, or null. */
	@Nullable
	public static State current() {
		return current;
	}

	/** Client tick: where would the held wreck lie? */
	public static void tick(MinecraftClient client) {
		ClientPlayerEntity player = client.player;
		ClientWorld world = client.world;
		ItemStack held = player == null ? ItemStack.EMPTY : player.getMainHandStack();
		if (world == null || player == null || player.isSpectator() || !(held.getItem() instanceof TentItem item) || !item.tentType().isWreck()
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
		String problem = WreckPlacement.problem(world, pos, type, quarter);
		current = new State(type, pos.toImmutable(), quarter, problem);
		String message = problem == null ? "Clic droit : poser l'épave ici (" + type.frenchName() + ")" : problem;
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

	/** World rendering (before the entities): the translucent wreck. */
	public static void render(WorldRenderContext context) {
		State s = current;
		MinecraftClient mc = MinecraftClient.getInstance();
		if (s == null || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return;
		}
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		if (cam.squaredDistanceTo(s.pos().getX() + 0.5, s.pos().getY(), s.pos().getZ() + 0.5) > 200 * 200) {
			return;
		}
		MatrixStack matrices = context.matrices();
		matrices.push();
		matrices.translate(s.pos().getX() - cam.x, s.pos().getY() - cam.y, s.pos().getZ() - cam.z);
		WreckRenderer.renderPreview(matrices, context.commandQueue(), s.type(), s.quarter(), s.problem() == null ? FITS_COLOR : BLOCKED_COLOR);
		matrices.pop();
	}
}
