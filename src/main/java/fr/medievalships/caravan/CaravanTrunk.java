package fr.medievalships.caravan;

import java.util.OptionalInt;
import java.util.UUID;

import net.minecraft.entity.ContainerUser;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.Inventory;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.GenericContainerScreenHandler;
import net.minecraft.screen.ScreenHandlerType;
import net.minecraft.screen.SimpleNamedScreenHandlerFactory;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.MathHelper;

import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * The travelling trunk (1.43.0): one per owner, shared by his ten caravans and saved with the world in
 * {@link CaravanData} (a caravan itself is never saved). It opens in the vanilla chest screen, titled « Malle — <the
 * caravan's name> », by Shift + right click on the caravan or its horse (on foot), by the inventory key (E) aboard
 * ({@link CaravanEntity#openInventory}) or by the API. Its owner and the players allowed to board (the same rules:
 * {@code caravanPassengers}, his team, his list, {@code CaravanApi.PASSENGER_CHECK}) may use it; two of them see the same
 * trunk at once.
 *
 * <p>Nothing is ever duplicated nor dropped: the screen closes as soon as the caravan is dismissed or removed, the player
 * goes more than {@value #REACH} blocks away from it (unless aboard) or may not board it any more (vanilla checks
 * {@link View#canPlayerUse} each tick); the stack held on the cursor when it closes goes back into the player's
 * inventory, else into the trunk; each change marks the data to be saved. The rear door stays open while somebody has it
 * open ({@link CaravanEntity}).
 */
public final class CaravanTrunk {
	/** At most six rows: the slots of a trunk. */
	public static final int MAX_ROWS = 6, SIZE = MAX_ROWS * 9;
	/** How far (blocks, from the eyes to the caravan's box) a player on foot may use it. */
	public static final double REACH = 6.0;

	private CaravanTrunk() {
	}

	/** The setting {@code caravanes.trunk}. */
	public static boolean enabled() {
		return ConfigManager.server().caravanes.trunk;
	}

	/** The slots shown (the setting {@code caravanes.trunkRows} times nine). */
	public static int size() {
		return MathHelper.clamp(ConfigManager.server().caravanes.trunkRows, 1, MAX_ROWS) * 9;
	}

	/** An owner's trunk, live (every screen and the API share it; {@value #SIZE} slots, see {@link #rows}). */
	public static SimpleInventory of(MinecraftServer server, UUID owner) {
		return CaravanData.get(server).trunk(owner);
	}

	/** The rows a screen shows: the setting's, more when items lie further (the setting lowered since): nothing hidden. */
	static int rows(Inventory store) {
		int rows = size() / 9;
		for (int i = store.size() - 1; i >= rows * 9; i--) {
			if (!store.getStack(i).isEmpty()) {
				rows = i / 9 + 1;
				break;
			}
		}
		return MathHelper.clamp(rows, 1, MAX_ROWS);
	}

	/**
	 * May this player use this caravan's trunk now: enabled, the caravan there and its owner's, the player alive in its
	 * world, aboard it or within {@value #REACH} blocks, and allowed to board it.
	 */
	public static boolean mayUse(CaravanEntity c, PlayerEntity player) {
		if (!enabled() || c.isRemoved() || c.owner() == null || !(player instanceof ServerPlayerEntity p) || !p.isAlive() || p.isRemoved()
				|| p.isSpectator() || p.getEntityWorld() != c.getEntityWorld() || !CaravanManager.isActive(c)) {
			return false;
		}
		if (p.getVehicle() != c && c.getBoundingBox().squaredMagnitude(p.getEyePos()) > REACH * REACH) {
			return false;
		}
		return CaravanManager.mayBoard(c, p);
	}

	/** The caravan's name in the trunk's title. */
	static Text caravanName(CaravanType type) {
		return Text.translatableWithFallback("entity.medievalships." + type.entityId(), type.nameFr());
	}

	/** Opens a caravan's trunk for a player; false (and he is told why) when he may not. */
	public static boolean open(CaravanEntity c, ServerPlayerEntity player) {
		if (!enabled()) {
			player.sendMessage(Text.translatableWithFallback("medievalships.caravane.malle.coupee", "La malle de voyage est désactivée sur ce serveur.")
					.formatted(Formatting.YELLOW), true);
			return false;
		}
		UUID owner = c.owner();
		if (owner == null || c.isRemoved()) {
			return false;
		}
		if (!mayUse(c, player)) {
			player.sendMessage(Text.translatableWithFallback("medievalships.caravane.malle.refus", "Vous n'êtes pas autorisé à ouvrir la malle de %s.",
					c.ownerName()).formatted(Formatting.RED), true);
			return false;
		}
		SimpleInventory store = of(player.getEntityWorld().getServer(), owner);
		int rows = rows(store);
		// 1.44.0: in French in every language (the caravans' words are French whatever the game's language)
		Text title = Text.translatableWithFallback("container.medievalships.malle", "Malle — %s", Text.literal(c.caravanType().nameFr()));
		OptionalInt id = player.openHandledScreen(new SimpleNamedScreenHandlerFactory(
				(syncId, inventory, p) -> new Handler(type(rows), syncId, inventory, new View(c, store, rows * 9), rows), title));
		return id.isPresent();
	}

	private static ScreenHandlerType<GenericContainerScreenHandler> type(int rows) {
		return switch (rows) {
			case 1 -> ScreenHandlerType.GENERIC_9X1;
			case 2 -> ScreenHandlerType.GENERIC_9X2;
			case 4 -> ScreenHandlerType.GENERIC_9X4;
			case 5 -> ScreenHandlerType.GENERIC_9X5;
			case 6 -> ScreenHandlerType.GENERIC_9X6;
			default -> ScreenHandlerType.GENERIC_9X3;
		};
	}

	/** The chest screen over a trunk: the stack on the cursor when it closes is never dropped. */
	public static final class Handler extends GenericContainerScreenHandler {
		private final CaravanEntity caravan;
		private final SimpleInventory store;

		Handler(ScreenHandlerType<?> type, int syncId, PlayerInventory playerInventory, View view, int rows) {
			super(type, syncId, playerInventory, view, rows);
			this.caravan = view.caravan;
			this.store = view.store;
		}

		/** The caravan it was opened at. */
		public CaravanEntity caravan() {
			return caravan;
		}

		@Override
		public void onClosed(PlayerEntity player) {
			ItemStack cursor = getCursorStack();
			if (!cursor.isEmpty() && player instanceof ServerPlayerEntity p) {
				// back into his inventory (unless he is leaving: his inventory is already saved), else into the trunk
				if (!p.isDisconnected() && !p.isRemoved()) {
					p.getInventory().insertStack(cursor);
				}
				if (!cursor.isEmpty()) {
					cursor = store.addStack(cursor);
				}
				if (!cursor.isEmpty() && !p.isDisconnected()) {
					p.getInventory().insertStack(cursor);
				}
				setCursorStack(cursor.isEmpty() ? ItemStack.EMPTY : cursor);
			}
			super.onClosed(player);
		}
	}

	/** One screen's view of an owner's trunk: its first slots, the checks against the caravan it was opened at. */
	static final class View implements Inventory {
		final CaravanEntity caravan;
		final SimpleInventory store;
		private final int size;

		View(CaravanEntity caravan, SimpleInventory store, int size) {
			this.caravan = caravan;
			this.store = store;
			this.size = Math.min(size, store.size());
		}

		@Override
		public int size() {
			return size;
		}

		@Override
		public boolean isEmpty() {
			for (int i = 0; i < size; i++) {
				if (!store.getStack(i).isEmpty()) {
					return false;
				}
			}
			return true;
		}

		@Override
		public ItemStack getStack(int slot) {
			return slot >= 0 && slot < size ? store.getStack(slot) : ItemStack.EMPTY;
		}

		@Override
		public ItemStack removeStack(int slot, int amount) {
			return slot >= 0 && slot < size ? store.removeStack(slot, amount) : ItemStack.EMPTY;
		}

		@Override
		public ItemStack removeStack(int slot) {
			return slot >= 0 && slot < size ? store.removeStack(slot) : ItemStack.EMPTY;
		}

		@Override
		public void setStack(int slot, ItemStack stack) {
			if (slot >= 0 && slot < size) {
				store.setStack(slot, stack);
			}
		}

		@Override
		public void markDirty() {
			store.markDirty();
		}

		@Override
		public boolean canPlayerUse(PlayerEntity player) {
			return mayUse(caravan, player);
		}

		@Override
		public void onOpen(ContainerUser user) {
			if (user.asLivingEntity() instanceof ServerPlayerEntity p) {
				caravan.trunkOpened(p);
			}
		}

		@Override
		public void onClose(ContainerUser user) {
			store.markDirty(); // whatever happened in the screen is saved
			if (user.asLivingEntity() instanceof ServerPlayerEntity p) {
				caravan.trunkClosed(p);
			}
		}

		@Override
		public void clear() {
			for (int i = 0; i < size; i++) {
				store.setStack(i, ItemStack.EMPTY);
			}
		}
	}
}
