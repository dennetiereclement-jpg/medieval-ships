package fr.medievalships.bataille;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import net.minecraft.block.BlockState;
import net.minecraft.command.permission.LeveledPermissionPredicate;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.BlockPos;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.TentesApi;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.tent.TentBlock;

/**
 * The forge tent's anvil (1.41.0): a right click on its zone ({@code "anvil"} of the descriptor), checked on the server,
 * fires {@link TentesApi#ANVIL_USED} (another mod may open its repair system and cancel what follows), then runs the command
 * the admin configured ({@code "tentes": {"anvilCommand"}}) as the player, at his position, silently, with the permission
 * level of a command block (2) — only the config chooses the command, the player merely triggers it — else a short French
 * message. At most one use every {@link #COOLDOWN_TICKS} ticks per player.
 */
public final class TentAnvil {
	public static final int COOLDOWN_TICKS = 10;
	/** The server accepts an anvil at most this far from the player's eyes to its box (blocks). */
	public static final double REACH = 5.0;
	private static final Map<UUID, Integer> LAST_USE = new HashMap<>();
	/** Clicks handled since start-up (tests): the callbacks fired, the commands run. */
	public static volatile int uses, commandsRun;

	private TentAnvil() {
	}

	/** A click on the anvil {@code index} of the tent at {@code anchor} (server thread); false when refused. */
	public static boolean use(ServerPlayerEntity player, BlockPos anchor, int index) {
		if (player.isSpectator() || !(player.getEntityWorld() instanceof ServerWorld world) || !world.isPosLoaded(anchor)) {
			return false;
		}
		BlockState state = world.getBlockState(anchor);
		if (!(state.getBlock() instanceof TentBlock block) || !TenteTypes.contains(block.tentType())) {
			return false;
		}
		TentType type = block.tentType();
		List<TentType.Box> anvils = TenteTypes.spec(type).anvils(TentBlock.quarter(state));
		if (index < 0 || index >= anvils.size()) {
			return false;
		}
		TentType.Box b = anvils.get(index);
		double ex = player.getEyePos().x, ey = player.getEyePos().y, ez = player.getEyePos().z;
		double px = Math.max(anchor.getX() + 0.5 + b.x0(), Math.min(anchor.getX() + 0.5 + b.x1(), ex));
		double py = Math.max(anchor.getY() + b.y0(), Math.min(anchor.getY() + b.y1(), ey));
		double pz = Math.max(anchor.getZ() + 0.5 + b.z0(), Math.min(anchor.getZ() + 0.5 + b.z1(), ez));
		if ((px - ex) * (px - ex) + (py - ey) * (py - ey) + (pz - ez) * (pz - ez) > REACH * REACH) {
			return false;
		}
		MinecraftServer server = world.getServer();
		int now = server.getTicks();
		Integer last = LAST_USE.get(player.getUuid());
		if (last != null && now >= last && now - last < COOLDOWN_TICKS) {
			return true;
		}
		if (LAST_USE.size() > 256) {
			LAST_USE.values().removeIf(t -> now < t || now - t >= COOLDOWN_TICKS);
		}
		LAST_USE.put(player.getUuid(), now);
		uses++;
		ActionResult result = TentesApi.ANVIL_USED.invoker().onAnvilUse(player, world, anchor, type);
		if (result != ActionResult.PASS) {
			return true;
		}
		String command = ConfigManager.server().tentes.anvilCommand;
		if (command != null && !command.isBlank()) {
			ServerCommandSource source = player.getCommandSource(world).withAdditionalPermissions(LeveledPermissionPredicate.GAMEMASTERS).withSilent();
			try {
				server.getCommandManager().parseAndExecute(source, command);
				commandsRun++;
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.warn("tentes.anvilCommand: \"{}\" failed", command, e);
			}
		} else {
			player.sendMessage(Text.literal("Enclume de la forge — aucun système de réparation n'est relié.").formatted(Formatting.GRAY), true);
		}
		return true;
	}
}
