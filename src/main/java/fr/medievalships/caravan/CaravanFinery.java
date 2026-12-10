package fr.medievalships.caravan;

import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;

import net.minecraft.advancement.AdvancementEntry;
import net.minecraft.advancement.AdvancementProgress;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.registry.tag.ItemTags;
import net.minecraft.server.MinecraftServer;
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
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.biome.Biome;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.CaravanApi;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanDyes;
import fr.medievalships.core.caravan.CaravanJournal;
import fr.medievalships.core.caravan.CaravanMilestones;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.caravan.HorseFinery;
import fr.medievalships.data.ConfigManager;

/**
 * Finery, dye and travel journal (1.47.0, team C), server side.
 *
 * <ul>
 * <li>a dye in the owner's hand, a right click on the body: the canvas, the curtains and the hangings take its colour (the
 * parts its descriptor declares {@code "dyeable"}; the client recolours its texture), the dye used up (not in creative);
 * a water bucket washes them (the bucket kept). Saved per owner and per caravan type ({@link CaravanData#dye});</li>
 * <li>on the horse ({@link HorseCare#looksAtHorse}), the owner's feather gives it a plume, a dye colours the plume, small
 * flowers make a garland (three at most), a bell gives its collar bells that ring with its steps; shears take off the last
 * thing put on and give it back. Saved per owner, shared by his caravans ({@link CaravanData#finery});</li>
 * <li>the owner's travel journal ({@link Tracker}, {@link CaravanJournal}): distance, time driven, biomes, fords; the hearts
 * and the name from the companion horse's events; the arrivals and the beasts from {@link CaravanJournalEvents}; and the
 * advancements of the "Caravanes" tab ({@link CaravanMilestones}) granted from it.</li>
 * </ul>
 * The clicks of the companion horse (its foods, a name tag), of boarding and of the trunk (Shift) are left as they were:
 * {@link #interact} only takes the items above, standing, and gives {@code null} for anything else.
 */
public final class CaravanFinery {
	/** Ticks between two writes of a caravan's journal into the owner's (and its biome looked at). */
	public static final int FLUSH_TICKS = 20;
	/** What was done (the gametest): canvases dyed, washed, pieces of finery put on, taken off, plumes dyed, refusals, advancements granted. */
	public static int dyed, washed, adorned, sheared, plumesDyed, refused, granted;

	private CaravanFinery() {
	}

	/** Server init: the summoned caravans show their owner's dye and finery; the companion horse's events go into the journal. */
	public static void register() {
		CaravanApi.SUMMONED.register((caravan, owner) -> summoned(caravan, owner));
		CaravanBond.HEART_GAINED.register((server, owner, caravan, hearts, reason) -> {
			CaravanJournal j = CaravanData.get(server).journal(owner);
			if (j.hearts(hearts)) {
				changed(server, owner, j);
			}
		});
		CaravanBond.NAMED.register((server, owner, name) -> {
			if (name != null && !name.isEmpty()) {
				CaravanJournal j = CaravanData.get(server).journal(owner);
				if (!j.named) {
					j.named = true;
					changed(server, owner, j);
				}
			}
		});
		// what his journal earned while he was away (an arrival, a beast) granted when he comes back
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> server.execute(() -> {
			ServerPlayerEntity p = handler.player;
			if (p != null && ConfigManager.server().caravanes.journal) {
				grantEarned(server, p.getUuid(), CaravanData.get(server).journal(p.getUuid()));
			}
		}));
	}

	/** A caravan summoned: its owner's dye for its type and his finery shown; one more summon in his journal. */
	static void summoned(CaravanEntity c, ServerPlayerEntity owner) {
		MinecraftServer server = owner.getEntityWorld().getServer();
		CaravanData d = CaravanData.get(server);
		c.showFinery147(d.dye(owner.getUuid(), c.caravanType()), d.finery(owner.getUuid()));
		CaravanJournal j = d.journal(owner.getUuid());
		j.summons++;
		j.hearts(CaravanBond.hearts(server, owner.getUuid()));
		if (!d.horseName(owner.getUuid()).isEmpty()) {
			j.named = true;
		}
		changed(server, owner.getUuid(), j);
	}

	// ------------------------------------------------------------------ the right click

	/** What an item in hand is to the finery. */
	enum Use {
		DYE, WASH, PLUME, FLOWER, BELLS, SHEARS
	}

	@Nullable
	static Use use(ItemStack s) {
		if (s.isEmpty()) {
			return null;
		}
		if (dyeOf(s) != CaravanDyes.NONE) {
			return Use.DYE;
		}
		if (s.isOf(Items.WATER_BUCKET)) {
			return Use.WASH;
		}
		if (s.isOf(Items.FEATHER)) {
			return Use.PLUME;
		}
		if (s.isOf(Items.BELL)) {
			return Use.BELLS;
		}
		if (s.isOf(Items.SHEARS)) {
			return Use.SHEARS;
		}
		if (s.isIn(ItemTags.SMALL_FLOWERS)) {
			return Use.FLOWER;
		}
		return null;
	}

	/** The dye of a vanilla dye item ({@code minecraft:<colour>_dye}), {@link CaravanDyes#NONE} for anything else. */
	public static int dyeOf(ItemStack s) {
		Identifier id = Registries.ITEM.getId(s.getItem());
		if (!"minecraft".equals(id.getNamespace()) || !id.getPath().endsWith("_dye")) {
			return CaravanDyes.NONE;
		}
		return CaravanDyes.byId(id.getPath());
	}

	/**
	 * A right click on the caravan (its first line, {@link CaravanEntity#interact}): a dye or a water bucket on the body, a
	 * feather, a flower, a bell, a dye or shears on the horse, by a player on foot and standing; null for anything else
	 * (the click goes on as before: the companion horse, boarding, the trunk).
	 */
	@Nullable
	public static ActionResult interact(CaravanEntity c, PlayerEntity player, Hand hand) {
		if (player.getVehicle() == c || player.isSneaking() || player.hasVehicle()) {
			return null;
		}
		ItemStack stack = player.getStackInHand(hand);
		Use use = use(stack);
		if (use == null) {
			return null;
		}
		CaravanSettings cs = ConfigManager.server().caravanes;
		boolean onHorse = HorseCare.looksAtHorse(c.solidBoxes(), player.getEyePos().x, player.getEyePos().y, player.getEyePos().z,
				player.getRotationVector().x, player.getRotationVector().y, player.getRotationVector().z, HorseCare.REACH);
		boolean horseUse = use != Use.WASH && onHorse && cs.finery;
		boolean bodyUse = !onHorse && cs.dyeing && (use == Use.DYE || use == Use.WASH && c.tarpDye() != CaravanDyes.NONE);
		if (use == Use.SHEARS && (!horseUse || c.finery().isEmpty())) {
			return null; // shears on the body or on a bare horse: boarding as before
		}
		if (!horseUse && !bodyUse) {
			return null;
		}
		if (c.getEntityWorld().isClient()) {
			return c.isOwner(player) ? ActionResult.SUCCESS : null;
		}
		if (!(player instanceof ServerPlayerEntity sp) || !(c.getEntityWorld() instanceof ServerWorld world) || c.owner() == null) {
			return null;
		}
		if (!c.isOwner(sp)) {
			if (use == Use.WASH) {
				return null;
			}
			refused++;
			tell(sp, horseUse ? "medievalships.caravane.parure.pas_a_vous" : "medievalships.caravane.teinture.pas_a_vous",
					horseUse ? "Seul son propriétaire peut parer ce cheval." : "Seul son propriétaire peut teindre cette caravane.", Formatting.RED);
			return ActionResult.FAIL;
		}
		return horseUse ? onHorse(world, c, sp, stack, use) : onBody(world, c, sp, stack, use);
	}

	/** A dye or a water bucket on the body. */
	private static ActionResult onBody(ServerWorld world, CaravanEntity c, ServerPlayerEntity sp, ItemStack stack, Use use) {
		CaravanData d = CaravanData.get(world.getServer());
		UUID o = c.owner();
		Vec3d mid = bodyMiddle(c);
		if (use == Use.WASH) {
			d.setDye(o, c.caravanType(), CaravanDyes.NONE);
			c.showFinery147(CaravanDyes.NONE, c.finery());
			washed++;
			world.playSound(null, mid.x, mid.y, mid.z, SoundEvents.ITEM_BUCKET_EMPTY, SoundCategory.PLAYERS, 0.8f, 1.0f);
			world.spawnParticles(ParticleTypes.SPLASH, mid.x, mid.y + 0.8, mid.z, 40, 1.0, 0.6, 1.4, 0.1);
			tell(sp, "medievalships.caravane.teinture.lavee", "La bâche est lavée : elle retrouve ses couleurs.", Formatting.AQUA);
			return ActionResult.SUCCESS;
		}
		int dye = dyeOf(stack);
		if (c.spec().dyeable().isEmpty()) {
			refused++;
			tell(sp, "medievalships.caravane.teinture.rien", "Cette caravane n'a pas de tissu à teindre.", Formatting.YELLOW);
			return ActionResult.FAIL;
		}
		if (!d.setDye(o, c.caravanType(), dye)) {
			refused++;
			tell(sp, "medievalships.caravane.teinture.deja", "La bâche est déjà de cette couleur.", Formatting.YELLOW);
			return ActionResult.FAIL;
		}
		c.showFinery147(dye, c.finery());
		stack.decrementUnlessCreative(1, sp);
		dyed++;
		world.playSound(null, mid.x, mid.y, mid.z, SoundEvents.ITEM_DYE_USE, SoundCategory.PLAYERS, 1.0f, 1.0f);
		world.spawnParticles(new DustParticleEffect(CaravanDyes.rgb(dye), 1.2f), mid.x, mid.y + 0.8, mid.z, 30, 1.0, 0.7, 1.4, 0.02);
		world.spawnParticles(ParticleTypes.HAPPY_VILLAGER, mid.x, mid.y + 1.4, mid.z, 6, 0.8, 0.4, 1.0, 0.02);
		sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.teinture.faite", "La bâche est teinte en %s.", CaravanDyes.french(dye))
				.formatted(Formatting.GREEN), true);
		c.situationEvent(CaravanChatter.Situation.TARP_DYED);
		CaravanJournal j = d.journal(o);
		if (!j.dyed) {
			j.dyed = true;
			changed(world.getServer(), o, j);
		}
		return ActionResult.SUCCESS;
	}

	/** A feather, a flower, a bell, a dye or shears on the horse. */
	private static ActionResult onHorse(ServerWorld world, CaravanEntity c, ServerPlayerEntity sp, ItemStack stack, Use use) {
		CaravanData d = CaravanData.get(world.getServer());
		UUID o = c.owner();
		HorseFinery f = d.finery(o);
		String horse = horseName(c);
		Vec3d head = horseHead(c);
		SoundEvent sound = null;
		float pitch = 1.0f;
		CaravanChatter.Situation say = null;
		switch (use) {
			case PLUME -> {
				if (f.addPlume() != HorseFinery.Added.ADDED) {
					return refuse(sp, "medievalships.caravane.parure.plumet_deja", "%s porte déjà un plumet.", horse);
				}
				tell(sp, "medievalships.caravane.parure.plumet", "Un plumet orne la tête de %s.", Formatting.GREEN, horse);
				sound = SoundEvents.BLOCK_WOOL_PLACE;
				say = CaravanChatter.Situation.PLUME;
			}
			case FLOWER -> {
				String id = Registries.ITEM.getId(stack.getItem()).toString();
				if (f.addFlower(id) != HorseFinery.Added.ADDED) {
					return refuse(sp, "medievalships.caravane.parure.guirlande_pleine", "La guirlande de %s est complète (trois fleurs).", horse);
				}
				tell(sp, "medievalships.caravane.parure.fleur", "Une fleur de plus à la guirlande de %s (%s/3).", Formatting.GREEN, horse,
						String.valueOf(f.flowers()));
				sound = SoundEvents.BLOCK_GRASS_PLACE;
				pitch = 1.3f;
				say = f.flowers() == 1 ? CaravanChatter.Situation.GARLAND : null;
			}
			case BELLS -> {
				if (f.addBells() != HorseFinery.Added.ADDED) {
					return refuse(sp, "medievalships.caravane.parure.grelots_deja", "%s porte déjà des grelots.", horse);
				}
				tell(sp, "medievalships.caravane.parure.grelots", "Des grelots tintent au collier de %s.", Formatting.GREEN, horse);
				sound = SoundEvents.BLOCK_BELL_USE;
				pitch = 2.0f;
				say = CaravanChatter.Situation.BELLS;
			}
			case DYE -> {
				int dye = dyeOf(stack);
				if (!f.hasPlume()) {
					return refuse(sp, "medievalships.caravane.parure.plumet_absent", "%s n'a pas de plumet à teindre (une plume d'abord).", horse);
				}
				if (!f.dyePlume(dye)) {
					return refuse(sp, "medievalships.caravane.parure.plumet_meme", "Le plumet de %s est déjà de cette couleur.", horse);
				}
				plumesDyed++;
				tell(sp, "medievalships.caravane.parure.plumet_teint", "Le plumet de %s est teint en %s.", Formatting.GREEN, horse, CaravanDyes.french(dye));
				sound = SoundEvents.ITEM_DYE_USE;
				world.spawnParticles(new DustParticleEffect(CaravanDyes.rgb(dye), 0.9f), head.x, head.y + 0.6, head.z, 14, 0.2, 0.3, 0.2, 0.01);
			}
			case SHEARS -> {
				HorseFinery.Piece p = f.removeLast();
				if (p == null) {
					return null;
				}
				ItemStack back = switch (p.kind()) {
					case PLUME -> new ItemStack(Items.FEATHER);
					case BELLS -> new ItemStack(Items.BELL);
					case FLOWER -> Identifier.tryParse(p.item()) == null ? ItemStack.EMPTY : new ItemStack(Registries.ITEM.get(Identifier.tryParse(p.item())));
				};
				if (!back.isEmpty() && back.getItem() != Items.AIR) {
					sp.getInventory().offerOrDrop(back);
				}
				sheared++;
				String what = switch (p.kind()) {
					case PLUME -> "le plumet";
					case BELLS -> "les grelots";
					case FLOWER -> "une fleur de la guirlande";
				};
				tell(sp, "medievalships.caravane.parure.retire", "Vous retirez %s.", Formatting.YELLOW, what);
				sound = SoundEvents.ENTITY_SHEEP_SHEAR;
			}
			default -> {
				return null;
			}
		}
		d.setFinery(o, f);
		c.showFinery147(c.tarpDye(), f);
		CaravanEntity active = CaravanManager.active(o);
		if (active != null && active != c) {
			active.showFinery147(active.tarpDye(), f);
		}
		if (use != Use.SHEARS) {
			if (use != Use.DYE) {
				adorned++;
			}
			stack.decrementUnlessCreative(1, sp);
			world.spawnParticles(ParticleTypes.HAPPY_VILLAGER, head.x, head.y + 0.4, head.z, 6, 0.3, 0.3, 0.3, 0.02);
		}
		if (sound != null) {
			world.playSound(null, head.x, head.y, head.z, sound, SoundCategory.PLAYERS, use == Use.BELLS ? 0.4f : 0.9f, pitch);
		}
		if (say != null) {
			c.situationEvent(say);
		}
		if (f.complete()) {
			CaravanJournal j = d.journal(o);
			if (!j.adorned) {
				j.adorned = true;
				tell(sp, "medievalships.caravane.parure.complete", "%s est paré de la tête au collier !", Formatting.GOLD, capital(horse));
				changed(world.getServer(), o, j);
			}
		}
		return ActionResult.SUCCESS;
	}

	private static ActionResult refuse(ServerPlayerEntity sp, String key, String fallback, Object... args) {
		refused++;
		tell(sp, key, fallback, Formatting.YELLOW, args);
		return ActionResult.FAIL;
	}

	private static void tell(ServerPlayerEntity sp, String key, String fallback, Formatting color, Object... args) {
		sp.sendMessage(Text.translatableWithFallback(key, fallback, args).formatted(color), true);
	}

	/** The horse in a sentence: its name, or "votre cheval". */
	static String horseName(CaravanEntity c) {
		String n = c.horseName();
		return n == null || n.isEmpty() ? "votre cheval" : n;
	}

	private static String capital(String s) {
		return s.isEmpty() ? s : Character.toUpperCase(s.charAt(0)) + s.substring(1);
	}

	/** The middle of the body (world). */
	private static Vec3d bodyMiddle(CaravanEntity c) {
		double[] b = c.spec().bodyBounds();
		double[] w = c.pose().toWorld((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2);
		return new Vec3d(w[0], w[1], w[2]);
	}

	/** About the horse's head (world). */
	private static Vec3d horseHead(CaravanEntity c) {
		double[] h = c.horseWorldXZ();
		double yaw = Math.toRadians(c.horseYaw(1f));
		return new Vec3d(h[0] - Math.sin(yaw) * 1.3, c.getY() + 2.1, h[1] + Math.cos(yaw) * 1.3);
	}

	// ------------------------------------------------------------------ the journal and the advancements

	/** An owner's journal changed: saved, and the advancements it earns granted (when he is here). */
	static void changed(MinecraftServer server, UUID owner, CaravanJournal j) {
		CaravanData.get(server).markDirty();
		grantEarned(server, owner, j);
	}

	/** Grants an owner (when he is here) every advancement of the tab his journal earns and he lacks; returns how many. */
	public static int grantEarned(MinecraftServer server, UUID owner, CaravanJournal j) {
		if (!ConfigManager.server().caravanes.caravanAdvancements) {
			return 0;
		}
		ServerPlayerEntity p = server.getPlayerManager().getPlayer(owner);
		if (p == null) {
			return 0;
		}
		int n = 0;
		for (CaravanMilestones.Milestone m : CaravanMilestones.earned(j)) {
			if (grant(p, m)) {
				n++;
				if (m != CaravanMilestones.Milestone.RACINE) {
					CaravanEntity c = CaravanManager.active(owner);
					if (c != null) {
						c.situationEvent(CaravanChatter.Situation.ADVANCEMENT);
					}
				}
			}
		}
		return n;
	}

	/** Grants one advancement of the tab (true when it was just granted). */
	public static boolean grant(ServerPlayerEntity p, CaravanMilestones.Milestone m) {
		AdvancementEntry e = advancement(p.getEntityWorld().getServer(), m);
		if (e == null) {
			return false;
		}
		AdvancementProgress progress = p.getAdvancementTracker().getProgress(e);
		if (progress.isDone()) {
			return false;
		}
		boolean g = p.getAdvancementTracker().grantCriterion(e, CaravanMilestones.CRITERION);
		if (g) {
			granted++;
		}
		return g;
	}

	/** Has a player this advancement of the tab? */
	public static boolean has(ServerPlayerEntity p, CaravanMilestones.Milestone m) {
		AdvancementEntry e = advancement(p.getEntityWorld().getServer(), m);
		return e != null && p.getAdvancementTracker().getProgress(e).isDone();
	}

	@Nullable
	static AdvancementEntry advancement(MinecraftServer server, CaravanMilestones.Milestone m) {
		return server.getAdvancementLoader().get(MedievalShips.id(m.path()));
	}

	/** How many advancements of the tab a player has, the root left out. */
	public static int done(ServerPlayerEntity p) {
		int n = 0;
		for (CaravanMilestones.Milestone m : CaravanMilestones.Milestone.values()) {
			if (m != CaravanMilestones.Milestone.RACINE && has(p, m)) {
				n++;
			}
		}
		return n;
	}

	/**
	 * A caravan's part of its owner's journal (server, one per caravan): the distance it covers, the time it is driven, the
	 * fords it crosses, gathered each tick and written into the owner's journal every {@value #FLUSH_TICKS} ticks, with the
	 * biome it is in when it moved; nothing is looked at while it stands still.
	 */
	static final class Tracker {
		private double lastX = Double.NaN, lastZ;
		private double distance;
		private long ticks;
		private int fords, clock;
		private boolean inFord;

		void tick(ServerWorld world, CaravanEntity c, boolean driven) {
			// 1.49.0 (équipe O3): timed for the server bench (fr.medievalships.core.ServerPerf)
			long perf0 = System.nanoTime();
			tickTimed149(world, c, driven);
			fr.medievalships.core.ServerPerf.time(fr.medievalships.core.ServerPerf.JOURNAL, perf0);
		}

		private void tickTimed149(ServerWorld world, CaravanEntity c, boolean driven) {
			UUID o = c.owner();
			if (o == null || !ConfigManager.server().caravanes.journal) {
				lastX = Double.NaN;
				return;
			}
			double x = c.getX(), z = c.getZ();
			if (!Double.isNaN(lastX)) {
				double dx = x - lastX, dz = z - lastZ, d = Math.sqrt(dx * dx + dz * dz);
				if (d > 1e-4 && d <= CaravanJournal.MAX_STEP) {
					distance += d;
				}
			}
			lastX = x;
			lastZ = z;
			if (driven) {
				ticks++;
			}
			float share = c.fordShare();
			if (!inFord && share >= 0.5f && Math.abs(c.forwardSpeed()) > 0.01) {
				inFord = true;
				fords++;
			} else if (inFord && share < 0.05f) {
				inFord = false;
			}
			if (++clock < FLUSH_TICKS) {
				return;
			}
			clock = 0;
			if (distance <= 0 && ticks == 0 && fords == 0) {
				return;
			}
			MinecraftServer server = world.getServer();
			CaravanJournal j = CaravanData.get(server).journal(o);
			j.distance += distance;
			j.drive(ticks);
			for (int i = 0; i < fords; i++) {
				j.ford();
			}
			if (distance > 0) {
				RegistryEntry<Biome> biome = world.getBiome(BlockPos.ofFloored(x, c.getY() + 1, z));
				biome.getKey().ifPresent(k -> j.biome(k.getValue().toString()));
			}
			distance = 0;
			ticks = 0;
			fords = 0;
			changed(server, o, j);
		}
	}
}
