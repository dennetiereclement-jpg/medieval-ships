package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.Identifier;
import net.minecraft.world.biome.Biome;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.CaravanApi;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanPatina;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanWeather;
import fr.medievalships.data.ConfigManager;

/**
 * The patina of a caravan, server side (1.49.0, team A): its mud and its dust ({@link CaravanPatina}) worked out at each
 * step of its weather ({@link CaravanLife}, every half second) from the ground under its wheels, the snow its roof sheds
 * when it breaks into a gallop, sent to the clients in the weather's number ({@link CaravanEntity#weatherPacked}: the dust in
 * its free byte, the mud in place of the 1.46 one); saved with its owner's caravans ({@link CaravanData#patina149}, by type,
 * the snow with it) when it goes and now and then, put back when it comes; washed by its owner (a water bucket, a sponge:
 * {@link #interact}) in a second and a half of splashes. No new synced data.
 */
public final class CaravanPatinaServer {
	/** Ticks of a wash; how much of the mud each of them takes away (the dust half as much more, the snow too). */
	static final int WASH_TICKS = 30;
	static final double WASH_PER_TICK = 1.0 / 24;
	/** Weather steps (half seconds) between two saves of a caravan out, and the least change saved then. */
	static final int SAVE_STEPS = 60;
	static final double SAVE_CHANGE = 0.02;
	/** Gametest: washes begun, refused (another player's sponge), patinas saved and put back, bursts of snow shed at a gallop. */
	public static long washes, washRefused, saves, restores, snowBursts;
	/** Gametest: the weather's steps with the patina, and the time spent in them (nanoseconds). */
	public static long steps149, stepNanos;

	final CaravanPatina patina = new CaravanPatina();
	/** Saved with its owner's caravans (false: one of a test row, which comes and goes without a trace). */
	private boolean persist;
	private boolean galloping;
	private int washTicks, steps;
	private double savedMud, savedDust, savedSnow;

	private static final List<CaravanEntity> WASHING = new ArrayList<>();

	public static void register() {
		CaravanApi.SUMMONED.register((caravan, owner) -> {
			try {
				restore(caravan, owner.getUuid());
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("Could not put a caravan's patina back", e);
			}
		});
		CaravanApi.DISMISSED.register((caravan, owner, reason) -> {
			try {
				save(caravan);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("Could not save a caravan's patina", e);
			}
		});
		ServerTickEvents.END_SERVER_TICK.register(server -> tickWashes());
	}

	// ------------------------------------------------------------------ the weather's step

	/**
	 * One step of the weather ({@link CaravanLife}, {@code seconds} long): the patina by the ground under the first wheel
	 * ({@code block}: the bed of a ford in water), the rain on the caravan, the blocks {@code travelled}; the mud of the
	 * weather follows it; the snow shed at a gallop. Nothing with {@code caravanes.patina} off (the 1.46 mud then).
	 */
	static void step(CaravanEntity c, CaravanMotion m, CaravanWeather weather, RegistryEntry<Biome> biome, String block, boolean inWater,
			boolean raining, double travelled, double seconds) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		CaravanPatinaServer p = c.patina149;
		if (!cs.patina) {
			p.galloping = false;
			return;
		}
		long t0 = System.nanoTime();
		String biomeId = biome.getKey().map(k -> k.getValue().toString()).orElse("");
		CaravanPatina.Terrain t = CaravanPatina.terrain(block, inWater, raining || CaravanPatina.marsh(biomeId));
		p.patina.step(seconds, t, travelled, raining, cs.patinaSpeed);
		weather.mud = p.patina.mud;
		boolean gallop = CaravanPatina.galloping(m.speed, cs.mediumSpeed, cs.maxSpeed);
		boolean started = gallop && !p.galloping;
		p.galloping = gallop;
		double before = weather.snow;
		weather.snow = CaravanPatina.shed(before, seconds, gallop, started);
		if (started && before - weather.snow > CaravanPatina.SNOW_BURST * 0.5) {
			snowBursts++;
		}
		if (++p.steps % SAVE_STEPS == 0) {
			p.saveIfChanged(c, weather);
		}
		steps149++;
		stepNanos += System.nanoTime() - t0;
	}

	/** The weather's number with the patina ({@link CaravanEntity#lifeWeather}): its dust, and its mud in place of the weather's. */
	int pack(int weather) {
		if (!ConfigManager.server().caravanes.patina) {
			return weather & 0x00FFFFFF;
		}
		return CaravanPatina.withMud(patina.withDust(weather), patina.mud);
	}

	// ------------------------------------------------------------------ saved with the owner's caravans

	/** A caravan summoned: its patina and its snow as its owner's caravan of this type was left (none for a test row's). */
	static void restore(CaravanEntity c, UUID owner) {
		if (!(c.getEntityWorld() instanceof ServerWorld world) || owner == null) {
			return;
		}
		CaravanPatinaServer p = c.patina149;
		// with the patina off, nothing kept nor put back (the 1.46 weather as it was)
		p.persist = CaravanManager.active(owner) == c && ConfigManager.server().caravanes.patina;
		if (!p.persist) {
			return;
		}
		double[] v = CaravanPatina.load(CaravanData.get(world.getServer()).patina149(owner, c.caravanType()));
		p.patina.set(v[0], v[1], v[2]);
		CaravanWeather w = c.weather149();
		w.snow = Math.max(w.snow, v[3]);
		w.mud = p.patina.mud;
		p.savedMud = v[0];
		p.savedDust = v[1];
		p.savedSnow = v[3];
		c.lifeWeather(w.pack());
		if (v[0] > 0 || v[1] > 0 || v[3] > 0) {
			restores++;
		}
	}

	/** A caravan gone (dismissed, replaced, unloaded, the server stopping): its patina saved for the next time. */
	static void save(CaravanEntity c) {
		c.patina149.saveIfChanged(c, c.weather149(), true);
	}

	private void saveIfChanged(CaravanEntity c, CaravanWeather w) {
		saveIfChanged(c, w, Math.abs(patina.mud - savedMud) >= SAVE_CHANGE || Math.abs(patina.dust - savedDust) >= SAVE_CHANGE
				|| Math.abs(w.snow - savedSnow) >= SAVE_CHANGE);
	}

	private void saveIfChanged(CaravanEntity c, CaravanWeather w, boolean now) {
		UUID owner = c.owner();
		if (!persist || !now || owner == null || !(c.getEntityWorld() instanceof ServerWorld world)) {
			return;
		}
		if (!ConfigManager.server().caravanes.patina) {
			return; // the patina turned off since: its last saved state kept as it was
		}
		String s = CaravanPatina.save(patina.mud, patina.dust, patina.red, w.snow);
		if (CaravanData.get(world.getServer()).setPatina149(owner, c.caravanType(), s)) {
			saves++;
		}
		savedMud = patina.mud;
		savedDust = patina.dust;
		savedSnow = w.snow;
	}

	// ------------------------------------------------------------------ the owner's wash

	/** Is this item a washing one: a water bucket, a sponge (dry or wet)? */
	static boolean washes(ItemStack s) {
		return s.isOf(Items.WATER_BUCKET) || s.isOf(Items.SPONGE) || s.isOf(Items.WET_SPONGE);
	}

	/** Anything to wash on a caravan by its synced weather (mud, dust, snow): the client's answer. */
	public static boolean dirty(int weatherPacked) {
		return CaravanWeather.mud(weatherPacked) >= 0.01 || CaravanPatina.dust(weatherPacked) >= 0.01 || CaravanWeather.snow(weatherPacked) >= 0.05;
	}

	/**
	 * A right click on the caravan (before the 1.47 finery, {@link CaravanEntity#interact}): a water bucket or a sponge in the
	 * hand of a player on foot and standing, the caravan dirty (mud, dust, snow): its owner washes it; another player's bucket
	 * does what it does (null), his sponge is refused. Null for anything else, or a clean caravan (the bucket then washes a
	 * dyed canvas, 1.47).
	 */
	@Nullable
	static ActionResult interact(CaravanEntity c, PlayerEntity player, Hand hand) {
		if (player.getVehicle() == c || player.isSneaking() || player.hasVehicle()) {
			return null;
		}
		ItemStack stack = player.getStackInHand(hand);
		CaravanSettings cs = ConfigManager.server().caravanes;
		if (!washes(stack) || !cs.patina || !cs.patinaWash || !dirty(c.weatherPacked())) {
			return null;
		}
		boolean bucket = stack.isOf(Items.WATER_BUCKET);
		if (c.getEntityWorld().isClient()) {
			return c.isOwner(player) ? ActionResult.SUCCESS : bucket ? null : ActionResult.FAIL;
		}
		if (!(player instanceof ServerPlayerEntity sp) || !(c.getEntityWorld() instanceof ServerWorld world) || c.owner() == null) {
			return null;
		}
		if (!c.isOwner(sp)) {
			if (bucket) {
				return null;
			}
			washRefused++;
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.patine.pas_a_vous", "Seul son propriétaire peut laver cette caravane.")
					.formatted(Formatting.RED), true);
			return ActionResult.FAIL;
		}
		startWash(world, c, bucket);
		if (stack.isOf(Items.SPONGE) && !sp.isCreative()) {
			// the dry sponge soaks up the dirty water
			stack.decrement(1);
			ItemStack wet = new ItemStack(Items.WET_SPONGE);
			if (stack.isEmpty()) {
				sp.setStackInHand(hand, wet);
			} else {
				sp.getInventory().offerOrDrop(wet);
			}
		}
		sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.patine.lavage", "Vous lavez votre caravane : la boue et la poussière s'en vont.")
				.formatted(Formatting.AQUA), true);
		return ActionResult.SUCCESS;
	}

	/** A wash begins (or goes on longer): a sound, splashes for {@value #WASH_TICKS} ticks. */
	static void startWash(ServerWorld world, CaravanEntity c, boolean bucket) {
		CaravanPatinaServer p = c.patina149;
		if (p.washTicks <= 0 && !WASHING.contains(c)) {
			WASHING.add(c);
		}
		p.washTicks = WASH_TICKS;
		washes++;
		double[] mid = bodyMiddle(c);
		SoundEvent first = bucket ? SoundEvents.ITEM_BUCKET_EMPTY : sound("block.sponge.absorb", SoundEvents.ITEM_BUCKET_FILL);
		world.playSound(null, mid[0], mid[1], mid[2], first, SoundCategory.PLAYERS, 0.9f, bucket ? 1.0f : 1.2f);
		world.playSound(null, mid[0], mid[1], mid[2], SoundEvents.ENTITY_GENERIC_SPLASH, SoundCategory.PLAYERS, 0.5f, 1.3f);
	}

	private static SoundEvent sound(String id, SoundEvent fallback) {
		return Registries.SOUND_EVENT.getOptionalValue(Identifier.ofVanilla(id)).orElse(fallback);
	}

	/** Each server tick: the washes going on. */
	private static void tickWashes() {
		if (WASHING.isEmpty()) {
			return;
		}
		for (int i = WASHING.size() - 1; i >= 0; i--) {
			CaravanEntity c = WASHING.get(i);
			if (c.isRemoved() || !(c.getEntityWorld() instanceof ServerWorld world) || !c.patina149.washTick(world, c)) {
				WASHING.remove(i);
			}
		}
	}

	/** A tick of a wash: the mud, the dust and the snow going, the body wet, splashes about it; false once it is over. */
	private boolean washTick(ServerWorld world, CaravanEntity c) {
		if (washTicks <= 0) {
			return false;
		}
		washTicks--;
		CaravanWeather w = c.weather149();
		patina.wash(WASH_PER_TICK);
		w.snow = Math.max(0, w.snow - WASH_PER_TICK * 1.5);
		w.wet = Math.max(w.wet, Math.min(1, w.wet + 0.08)); // 1.46: the body wet, it dries in a minute
		if (ConfigManager.server().caravanes.patina) {
			w.mud = patina.mud;
		}
		double[] b = c.spec().bodyBounds();
		if ((washTicks & 1) == 0) {
			// splashes along a side of the body, low (where the mud is), water running down
			double side = world.random.nextBoolean() ? b[0] - 0.1 : b[3] + 0.1;
			double z = b[2] + world.random.nextDouble() * (b[5] - b[2]);
			double y = 0.3 + world.random.nextDouble() * Math.max(0.5, Math.min(1.6, b[4]) - 0.3);
			double[] at = c.pose().toWorld(side, y, z);
			world.spawnParticles(ParticleTypes.SPLASH, at[0], at[1], at[2], 10, 0.15, 0.25, 0.4, 0.15);
			world.spawnParticles(ParticleTypes.FALLING_WATER, at[0], at[1] + 0.2, at[2], 3, 0.1, 0.2, 0.3, 0);
		}
		if (washTicks % 6 == 3) {
			// the horse's legs too
			double[] h = c.horseWorldXZ();
			world.spawnParticles(ParticleTypes.SPLASH, h[0], c.getY() + 0.5, h[1], 8, 0.35, 0.3, 0.6, 0.12);
		}
		if (washTicks == WASH_TICKS / 2) {
			double[] mid = bodyMiddle(c);
			world.playSound(null, mid[0], mid[1], mid[2], SoundEvents.ENTITY_GENERIC_SPLASH, SoundCategory.PLAYERS, 0.4f, 1.5f);
		}
		boolean over = washTicks <= 0 || !patina.dirty() && w.snow <= 0;
		if (over || washTicks % 3 == 0) {
			c.lifeWeather(w.pack());
		}
		if (over) {
			washTicks = 0;
			saveIfChanged(c, w, true);
			return false;
		}
		return true;
	}

	private static double[] bodyMiddle(CaravanEntity c) {
		double[] b = c.spec().bodyBounds();
		return c.pose().toWorld((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2);
	}

	// ------------------------------------------------------------------ gametest

	/** Server (gametest): the patina's levels and its snow, synced at once (the weather frozen or not, as {@link CaravanEntity#testWeather}). */
	public static void test(CaravanEntity c, double mud, double dust, double snow, boolean frozen) {
		CaravanWeather w = c.weather149();
		double wet = w.wet;
		c.patina149.patina.set(mud, dust, 0);
		c.testWeather(snow, wet, mud, frozen);
	}

	/** Server (gametest): mud, dust, snow, the wash going on (ticks left), saved with its owner's caravans. */
	public static double[] levels(CaravanEntity c) {
		CaravanPatinaServer p = c.patina149;
		return new double[] {p.patina.mud, p.patina.dust, c.weather149().snow, p.washTicks, p.persist ? 1 : 0};
	}

	/** Server (gametest): the saved patina of an owner's caravan type ("" for none). */
	public static String saved(CaravanEntity c) {
		return c.owner() == null || !(c.getEntityWorld() instanceof ServerWorld world) ? ""
				: CaravanData.get(world.getServer()).patina149(c.owner(), c.caravanType());
	}

	/** Server (gametest): forgets an owner's saved patinas (the test's clean up). */
	public static void forget(ServerWorld world, UUID owner) {
		CaravanData.get(world.getServer()).clearPatina149(owner);
	}
}
