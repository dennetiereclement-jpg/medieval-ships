package fr.medievalships.client.caravan;

import java.util.function.Consumer;

import org.lwjgl.glfw.GLFW;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.particle.ItemStackParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.render.CaravanCareView;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.CaravanPetPayload;

/**
 * The companion horse on the client (1.46.0, team A): the key "Flatter le cheval" (G by default, the mod's category) sends
 * {@link CaravanPetPayload} while the player drives his caravan; each caravan's fresh cares (a meal, a stroke, a fright, a
 * greeting: {@link CaravanEntity#careSerial}) are played once: the horse's animation ({@link CaravanCareView}), its sounds
 * (vanilla {@code entity.horse.eat}, the mod's soft neigh and snort, the vanilla anxious neigh), the crumbs of the food and
 * the hearts (particles, within {@code caravanes.effectsDistance}); a heart of the bond just filled sends up a few hearts.
 */
public final class CaravanBondClient {
	public static KeyBinding petKey;
	/** The gametest: strokes asked, cares and hearts played, the last care's animation. */
	public static int petsSent, caresPlayed, heartsPlayed;
	public static String lastCare;
	/** The key held: one stroke asked every this many ticks at most (the server keeps its own delay). */
	private static final int SEND_GAP = 10;
	private static int sendCooldown;
	/**
	 * 1.51.0 (équipe Z) : la même touche flatte la monture que le joueur conduit (posé par le client des montures ; vrai : une
	 * caresse demandée). Appelé seulement quand il ne conduit pas de caravane.
	 */
	public static volatile java.util.function.BooleanSupplier otherPet;

	private CaravanBondClient() {
	}

	/** Called once from {@link CaravansClientInit}, after {@link CaravanAmbianceClient#init} (its key category). */
	public static void init() {
		KeyBinding.Category category = CaravanAmbianceClient.whistleKey.getCategory();
		petKey = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.medievalships.caravan_pet", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_G, category));
		ClientTickEvents.END_CLIENT_TICK.register(CaravanBondClient::tick);
		Consumer<CaravanEntity> before = CaravanEntity.clientTicker;
		CaravanEntity.clientTicker = c -> {
			if (before != null) {
				before.accept(c);
			}
			caravanTick(c);
		};
	}

	private static void tick(MinecraftClient client) {
		if (sendCooldown > 0) {
			sendCooldown--;
		}
		KeyBinding key = petKey;
		while (key != null && key.wasPressed()) {
			if (sendCooldown == 0 && client.player != null && client.player.getVehicle() instanceof CaravanEntity c && c.isDriver(client.player)
					&& client.getNetworkHandler() != null && ClientPlayNetworking.canSend(CaravanPetPayload.ID)) {
				ClientPlayNetworking.send(CaravanPetPayload.INSTANCE);
				petsSent++;
				sendCooldown = SEND_GAP;
			} else if (sendCooldown == 0 && otherPet != null && otherPet.getAsBoolean()) {
				sendCooldown = SEND_GAP; // 1.51.0 (équipe Z): the monture driven
			}
		}
	}

	/** Each client tick of a caravan: its fresh care and heart, played once; its head kept on what it looks at. */
	private static void caravanTick(CaravanEntity c) {
		if (c.heardCareSerial != c.careSerial()) {
			c.heardCareSerial = c.careSerial();
			play(c);
		}
		if (c.heardBondSerial != c.bondSerial()) {
			c.heardBondSerial = c.bondSerial();
			heart(c);
		}
		float look = c.careLook();
		if (!Float.isNaN(look) && c.careAge(0) < 60) {
			CaravanCareView.lookAt(c, look);
		}
	}

	private static void play(CaravanEntity c) {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (!(c.getEntityWorld() instanceof ClientWorld world) || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return;
		}
		int kind = c.careKind();
		float look = c.careLook();
		lastCare = CaravanCareView.care(c, kind, Float.isNaN(look) ? Double.NaN : look);
		caresPlayed++;
		CaravanSettings s = ConfigManager.server().caravanes;
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		double d2 = cam.squaredDistanceTo(c.getX(), c.getY(), c.getZ());
		boolean audible = d2 < 48 * 48;
		boolean effects = d2 < s.effectsDistance * s.effectsDistance && s.particles && s.particleChance > 0;
		Vec3d m = muzzle(c, kind == HorseGait.CARE_EAT ? 0.7 : 0);
		switch (kind) {
			case HorseGait.CARE_EAT -> {
				if (audible) {
					// it chews: the vanilla horse eating, three times
					CaravanSoundsOnce.play("minecraft:entity.horse.eat", m, 0.8f, 1.0f, 2);
					CaravanSoundsOnce.play("minecraft:entity.horse.eat", m, 0.7f, 0.95f, 18);
					CaravanSoundsOnce.play("minecraft:entity.horse.eat", m, 0.6f, 1.05f, 34);
				}
				HorseCare.Food food = c.careFood();
				if (effects && food != null) {
					ItemStackParticleEffect crumbs = new ItemStackParticleEffect(ParticleTypes.ITEM, new ItemStack(item(food)));
					int n = (int) Math.ceil(8 * Math.min(1.5, s.particleChance));
					for (int i = 0; i < n; i++) {
						world.addParticleClient(crumbs, m.x + (world.random.nextDouble() - 0.5) * 0.3, m.y + world.random.nextDouble() * 0.2,
								m.z + (world.random.nextDouble() - 0.5) * 0.3, (world.random.nextDouble() - 0.5) * 0.08, 0.05 + world.random.nextDouble() * 0.06,
								(world.random.nextDouble() - 0.5) * 0.08);
					}
				}
			}
			case HorseGait.CARE_PET -> {
				if (audible) {
					// a soft, contented neigh, after the pats
					CaravanSoundsOnce.play(CaravanReactions.NEIGH, m, 0.35f, 1.25f, 10);
				}
				if (effects) {
					hearts(world, m, 3, s.particleChance);
				}
			}
			case HorseGait.CARE_SPOOK -> {
				if (audible) {
					CaravanSoundsOnce.play(CaravanReactions.SNORT, m, 0.75f, 0.9f, 0);
				}
			}
			case HorseGait.CARE_SHY -> {
				if (audible) {
					CaravanSoundsOnce.play(CaravanReactions.ANGRY, m, 0.8f, 1.2f, 2);
				}
			}
			case HorseGait.CARE_GREET -> {
				if (audible) {
					CaravanSoundsOnce.play(CaravanReactions.NEIGH, m, 0.6f, 1.1f, 0);
				}
				if (effects) {
					hearts(world, m, 1, s.particleChance);
				}
			}
			default -> {
			}
		}
	}

	/** A heart of the bond filled: a few hearts rise from the horse's head; a soft chime for its driver. */
	private static void heart(CaravanEntity c) {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (!(c.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		heartsPlayed++;
		CaravanSettings s = ConfigManager.server().caravanes;
		Vec3d m = muzzle(c, 0);
		if (s.particles && s.particleChance > 0) {
			hearts(world, m, 5, s.particleChance);
		}
		if (mc.player != null && c.isDriver(mc.player)) {
			CaravanSoundsOnce.play("minecraft:entity.experience_orb.pickup", m, 0.35f, 1.5f, 0);
		}
	}

	private static void hearts(ClientWorld world, Vec3d at, int count, double chance) {
		int n = Math.max(1, (int) Math.round(count * Math.min(1.5, chance)));
		for (int i = 0; i < n; i++) {
			world.addParticleClient(ParticleTypes.HEART, at.x + (world.random.nextDouble() - 0.5) * 0.6, at.y + 0.3 + world.random.nextDouble() * 0.3,
					at.z + (world.random.nextDouble() - 0.5) * 0.6, 0, 0.02, 0);
		}
	}

	private static Item item(HorseCare.Food food) {
		return switch (food) {
			case APPLE -> Items.APPLE;
			case CARROT -> Items.CARROT;
			case SUGAR -> Items.SUGAR;
			case WHEAT -> Items.WHEAT;
			case HAY -> Items.HAY_BLOCK;
			case GOLDEN_CARROT -> Items.GOLDEN_CARROT;
			case GOLDEN_APPLE -> Items.GOLDEN_APPLE;
		};
	}

	/** The horse's head, roughly ({@code down}: lowered to eat). */
	private static Vec3d muzzle(CaravanEntity c, double down) {
		double[] hl = c.horseLocal(1f);
		double[] local = new ShipPose(hl[0], hl[1], hl[2], c.articulation(1f)).toWorld(0, 1.6 - down, 1.25);
		double[] w = c.pose().toWorld(local[0], local[1], local[2]);
		return new Vec3d(w[0], w[1], w[2]);
	}
}
