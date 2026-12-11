package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.entity.event.v1.EntitySleepEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.CampfireBlock;
import net.minecraft.block.entity.CampfireBlockEntity;
import net.minecraft.entity.Entity;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.fluid.FluidState;
import net.minecraft.fluid.Fluids;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.item.ItemUsage;
import net.minecraft.item.Items;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.collection.DefaultedList;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.World;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCamp;
import fr.medievalships.core.caravan.CaravanCampProps;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanLanternLight;
import fr.medievalships.core.caravan.CaravanLanterns;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSeating;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.CampUsePayload;
import fr.medievalships.tent.Seats;

/**
 * A caravan's camp, the bivouac (1.49.0, team B; the rules: {@link CaravanCamp}). One per caravan, server and client.
 *
 * <ul>
 * <li>pitched at a stop by its owner (Shift + right click on the horse, {@code /caravane camp}): the horse steps out of
 * the shafts and grazes on its lead (it drinks when water is near), the awning unrolls on the clearer side (drawn by the
 * client from the body's boxes), a real campfire burns in front of it; the caravan does not move until the camp is
 * folded;</li>
 * <li>the fire: a vanilla campfire (its cooking of four foods, its light, its smoke and crackle, every mod's campfire
 * recipe) set by the server with the 1.48.1 lights' safeguards: only in plain air on a full block, where its owner may
 * change the world ({@code World#canEntityModifyAt}), told to the clients only; nobody can break it; saved with the
 * caravans' data until it is taken back, so that a crash leaves nothing (taken back once its chunk loads, its food
 * dropped on the spot by the game);</li>
 * <li>folded when its owner takes the bench, whistles, is sent far away (48 blocks), the route or "suis-moi" sets off, the
 * setting is turned off: the awning rolls up, the fire goes out (the food on it goes to the trunk, dropped by the fire
 * when the trunk is full), the horse comes back and backs into the shafts; dismissed, removed, its owner gone, the
 * server stopping: everything taken back at once;</li>
 * <li>the cocher (the player on the bench when it is pitched, or the owner's empty hand on the fire) sits by the fire; the
 * camp has its lines and the cocher whistles his airs; at night a click on the inside lies a player down in it (the night
 * skipped as in a bed, no spawn set).</li>
 * </ul>
 */
public final class CaravanBivouac {
	/** Set and taken back telling the clients only (no neighbour update): the 1.48.1 lights' flags. */
	static final int FLAGS = Block.NOTIFY_LISTENERS | Block.FORCE_STATE;
	/** The cleanup's pass: at most so many fires. */
	static final int CLEANUP_BATCH = 16;
	/** The cells looked at for the fire about its place (the place first). */
	private static final int[][] SPOTS = {{0, 0}, {1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {-1, -1}, {1, -1}, {-1, 1}};
	/** The horse's way: in the shafts, stepping out, free on its lead, coming back, turning, backing in. */
	public static final int HITCHED = 0, OUT = 1, FREE = 2, RETURN = 3, TURN = 4, BACKING = 5;
	/** The seat by the fire: so far from it, so high (a log, drawn by the client). */
	public static final double SEAT_FROM_FIRE = 1.35, SEAT_HEIGHT = 0.42;
	/** At most so many players lie in a caravan. */
	static final int MAX_SLEEPERS = 2;

	/** The campfires of every camp, saved (the server's), null before the server starts. */
	@Nullable
	private static CaravanLanternLight.Ledger fires;
	@Nullable
	private static MinecraftServer firesServer;
	/** Gametest: camps pitched and folded, fires lit, put out and cleaned (a crash's), players laid down, foods kept. */
	static int pitched, folded, firesLit, firesOut, cleaned, slept, foodsKept;

	// ---- this caravan's, server
	private CaravanCamp.State state = CaravanCamp.State.OFF;
	private double hx, hy, hz, hyaw;
	private int activity = CaravanCamp.IDLE, stage = HITCHED, stay, fireRetry, lastCooking, airIn = 600;
	private boolean out, arrived, callAfter, viaDone;
	@Nullable
	private CaravanCamp.Target target;
	private float harnessArt;
	@Nullable
	private BlockPos fire;
	private String fireDim = "";
	private final Set<UUID> sleepers = new HashSet<>();
	private final java.util.Random rng = new java.util.Random();
	/** Gametest: the last fold's reason. */
	private String lastFold = "";

	// ---- both sides
	@Nullable
	private CaravanCamp.Layout layout;
	private int layoutSide;
	private long seenState = Long.MIN_VALUE;
	private CaravanCamp.State seen = CaravanCamp.State.OFF;

	// ---- 1.49.2 (équipe B): the furniture; both sides: as the state says, made again when it changes
	private List<CaravanCampProps.Prop> props = List.of(), seatProps = List.of();
	private long propsKey = Long.MIN_VALUE;
	private double propsX = Double.NaN, propsY, propsZ, propsYaw;
	@Nullable
	private List<CaravanHull.OBox> propBoxes;
	private List<CaravanCampProps.Prop> boxesOf = List.of();
	private double boxesX = Double.NaN, boxesY, boxesZ, boxesYaw;
	@Nullable
	private Box broad, broadOf;
	// ---- 1.49.2 (équipe B), server: who sits where, who lies on the cot, the lantern's light block
	private int places;
	@Nullable
	private UUID cotSleeper;
	private long lampCell = CaravanLanternLight.NONE;
	private int lampLevel = -1;
	private String lampDim = "";
	/** Gametest: the next place the horse goes to is its hay (1), its trough (2), as it likes (0). */
	private int testMeal;
	/** The hay (1) or the trough (2) it goes to next, from the stake's outer side where it walks first (0: none). */
	private int mealNext;
	@Nullable
	private CaravanCamp.Target meal;

	// ---- client: the horse smoothed between the server's ticks
	private boolean cOut;
	private double cx, cy, cz, cyaw, lcx, lcy, lcz, lcyaw, cSpeed;
	private int cActivity;

	CaravanBivouac() {
	}

	static Text msg(String key, String french) {
		return Text.translatableWithFallback("medievalships.caravane.camp." + key, french);
	}

	// ------------------------------------------------------------------ what both sides read

	/** The camp's state as synced (both sides). */
	public CaravanCamp.State state(CaravanEntity c) {
		long v = c.campState149();
		if (v != seenState) {
			seenState = v;
			seen = CaravanCamp.State.unpack(v);
		}
		return seen;
	}

	/** Is a camp pitched (any phase)? */
	public boolean active(CaravanEntity c) {
		return state(c).active();
	}

	/** Its layout on a side (both sides; made once). */
	public CaravanCamp.Layout layout(CaravanEntity c, int side) {
		CaravanCamp.Layout l = layout;
		if (l == null || layoutSide != side) {
			CaravanSpec s = c.spec();
			l = layout = CaravanCamp.layout(s.boxes(), s.hitch(), s.shaftLength(), side);
			layoutSide = side;
		}
		return l;
	}

	/** Is the horse out of the shafts (its place and yaw are then the camp's)? */
	public boolean horseOut(CaravanEntity c) {
		return c.getEntityWorld().isClient() ? cOut : out;
	}

	/** The unhitched horse's origin in the body's frame {x, ground's height, z} at a frame; null in the shafts. */
	@Nullable
	public double[] horseLocal(CaravanEntity c, float tickDelta) {
		if (c.getEntityWorld().isClient()) {
			return cOut ? new double[] {MathHelper.lerp(tickDelta, lcx, cx), MathHelper.lerp(tickDelta, lcy, cy), MathHelper.lerp(tickDelta, lcz, cz)}
					: null;
		}
		return out ? new double[] {hx, hy, hz} : null;
	}

	/** The unhitched horse's yaw from the body's (degrees, positive to the right) at a frame; NaN in the shafts. */
	public double horseYawLocal(CaravanEntity c, float tickDelta) {
		if (c.getEntityWorld().isClient()) {
			return cOut ? lcyaw + ShipPose.wrapDegrees(cyaw - lcyaw) * tickDelta : Double.NaN;
		}
		return out ? hyaw : Double.NaN;
	}

	/** Client: the unhitched horse's speed (blocks per tick, negative backing in) for its gait, and what it does. */
	public double horseSpeed() {
		return cSpeed;
	}

	public int horseActivity(CaravanEntity c) {
		return c.getEntityWorld().isClient() ? cActivity : activity;
	}

	/** Is the cocher sitting by the fire (not driving)? */
	public boolean cocherAtFire(CaravanEntity c) {
		return state(c).cocherAtFire();
	}

	/** The fire's block centre, bottom, in the body's frame {x, y, z} (its layout's place when it has none). */
	public double[] fireLocal(CaravanEntity c) {
		CaravanCamp.State s = state(c);
		CaravanCamp.Layout l = layout(c, s.side());
		if (!s.fire()) {
			return new double[] {l.fireX(), 0, l.fireZ()};
		}
		double wx = MathHelper.floor(c.getX()) + s.fireDx() + 0.5, wy = MathHelper.floor(c.getY()) + s.fireDy(),
				wz = MathHelper.floor(c.getZ()) + s.fireDz() + 0.5;
		return c.pose().toLocal(wx, wy, wz);
	}

	/** The cocher's seat by the fire (the body's frame, facing the fire), null when he does not sit there. */
	@Nullable
	public CaravanSpec.Seat seatFor(CaravanEntity c, Entity passenger) {
		CaravanCamp.State s = state(c);
		CaravanSpec.Seat camp1492 = placeSeat(c, s, c.seatOf(passenger)); // 1.49.2 (équipe B): on a stool, a log, the cot
		if (camp1492 != null) {
			return camp1492;
		}
		if (!s.active() || !s.cocherAtFire() || c.seatOf(passenger) != CaravanSpec.DRIVER) {
			return null;
		}
		return fireSeat(c);
	}

	/** The seat by the fire: on a log beside it, towards the rear and the awning, facing it. */
	public CaravanSpec.Seat fireSeat(CaravanEntity c) {
		CaravanCamp.State s = state(c);
		CaravanCamp.Layout l = layout(c, s.side());
		double[] f = fireLocal(c);
		double sx = f[0] - l.side() * 0.45, sz = f[2] - SEAT_FROM_FIRE;
		float yaw = (float) ShipPose.yawOf(f[0] - sx, f[2] - sz);
		return new CaravanSpec.Seat(sx, f[1] + SEAT_HEIGHT, sz, yaw);
	}

	/** Where the cocher's words float at the camp (the body's frame), null away from the camp. */
	@Nullable
	public double[] bubbleLocal(CaravanEntity c) {
		CaravanCamp.State s = state(c);
		if (!s.active()) {
			return null;
		}
		if (s.cocherAtFire()) {
			CaravanSpec.Seat seat = fireSeat(c);
			return new double[] {seat.x(), seat.y() + 1.75, seat.z()};
		}
		double[] f = fireLocal(c);
		return new double[] {f[0], f[1] + 2.2, f[2]};
	}

	// ------------------------------------------------------------------ the client

	/** Client, each tick: the horse follows what the server says, smoothly. */
	void clientTick(CaravanEntity c) {
		CaravanCamp.Horse h = CaravanCamp.Horse.unpack(c.campHorse149());
		lcx = cx;
		lcy = cy;
		lcz = cz;
		lcyaw = cyaw;
		cActivity = h.activity();
		if (!h.out()) {
			cOut = false;
			cSpeed = 0;
			return;
		}
		if (!cOut || Math.hypot(h.x() - cx, h.z() - cz) > 3) {
			cOut = true;
			cx = lcx = h.x();
			cy = lcy = h.y();
			cz = lcz = h.z();
			cyaw = lcyaw = h.yaw();
			cSpeed = 0;
			return;
		}
		cx += (h.x() - cx) * 0.5;
		cy += (h.y() - cy) * 0.4;
		cz += (h.z() - cz) * 0.5;
		cyaw += ShipPose.wrapDegrees(h.yaw() - cyaw) * 0.5;
		double v = Math.hypot(cx - lcx, cz - lcz);
		v = v < 0.004 ? 0 : v;
		cSpeed += ((h.activity() == CaravanCamp.BACK ? -v : v) - cSpeed) * 0.5;
	}

	// ------------------------------------------------------------------ pitching and folding (server)

	/** Server: the owner's Shift + right click on his horse (empty hand): pitched, or why not; null: not handled (the trunk). */
	@Nullable
	ActionResult gesture(CaravanEntity c, ServerPlayerEntity player) {
		if (!ConfigManager.server().caravanes.camp || !c.isOwner(player) || !player.getMainHandStack().isEmpty() || active(c)) {
			return null;
		}
		Text why = pitch(c, player);
		if (why != null) {
			player.sendMessage(why.copy().formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		return ActionResult.SUCCESS;
	}

	/** Server: {@code /caravane camp}: its owner's caravan camps, or folds its camp. The words to tell. */
	public static Text campCommand(ServerPlayerEntity player) {
		CaravanEntity c = CaravanManager.active(player.getUuid());
		if (c == null || c.isRemoved() || c.getEntityWorld() != player.getEntityWorld()) {
			return msg("aucun", "Vous n'avez pas de caravane.").copy().formatted(Formatting.YELLOW);
		}
		if (!c.bivouac149().active(c) && CaravanCamp.tooFar(player.getX() - c.getX(), player.getZ() - c.getZ())) {
			return msg("trop_loin", "Votre caravane est trop loin pour camper.").copy().formatted(Formatting.YELLOW);
		}
		boolean was = c.bivouac149().active(c);
		Text t = c.bivouac149().command(c, player);
		return t.copy().formatted(was || c.bivouac149().active(c) ? Formatting.GOLD : Formatting.YELLOW);
	}

	/** Server: the command: the camp pitched, or folded when it stands. The words to tell. */
	Text command(CaravanEntity c, ServerPlayerEntity player) {
		if (active(c)) {
			if (state.phase() == CaravanCamp.FOLDING) {
				return msg("repli", "La caravane lève le camp…");
			}
			fold((ServerWorld) c.getEntityWorld(), c, "commande");
			return msg("repli", "La caravane lève le camp…");
		}
		Text why = pitch(c, player);
		return why != null ? why : msg("montage", "On monte le camp…");
	}

	/** Server: pitches camp; null when done, else why not. */
	@Nullable
	Text pitch(CaravanEntity c, ServerPlayerEntity player) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		if (!cs.camp) {
			return msg("desactive", "Le bivouac est désactivé sur ce serveur.");
		}
		if (!c.isOwner(player)) {
			return msg("proprietaire", "Seul le propriétaire de la caravane peut monter le camp.");
		}
		if (active(c)) {
			return msg("deja", "Le camp est déjà monté.");
		}
		if (!(c.getEntityWorld() instanceof ServerWorld world) || c.isRemoved()) {
			return msg("aucun", "Vous n'avez pas de caravane.");
		}
		if (Math.abs(c.forwardSpeed()) > 0.01 || c.called()) {
			return msg("arret", "Arrêtez d'abord la caravane.");
		}
		if (c.isTouchingWater() || !world.getFluidState(c.getBlockPos()).isEmpty()) {
			return msg("eau", "Impossible de camper les pieds dans l'eau.");
		}
		long now = world.getTime();
		int side = chooseSide(world, c);
		CaravanCamp.Layout l = layout(c, side);
		double[] st = c.pose().toWorld(l.stakeX(), 0, l.stakeZ());
		double g = groundAt(world, st[0], st[2], c.getY());
		int stakeDy8 = Double.isNaN(g) ? 0 : (int) Math.round((g - c.getY()) * 8);
		boolean cocher = c.driver() instanceof ServerPlayerEntity;
		state = new CaravanCamp.State(CaravanCamp.PITCHING, side, cocher, false, 0, 0, 0, stakeDy8, now);
		state = furnish1492(world, c, cs, l, state); // 1.49.2 (équipe B): its furniture, its cot
		places = 0;
		cotSleeper = null;
		harnessArt = c.articulation(1f);
		hy = c.horseDy(1f);
		out = false;
		stage = OUT;
		target = null;
		arrived = false;
		callAfter = false;
		fireRetry = 0;
		lastCooking = 0;
		airIn = 400 + rng.nextInt(600);
		sleepers.clear();
		sync(c);
		pitched++;
		double[] h = c.horseWorldXZ();
		world.playSound(null, h[0], c.getY() + 1.2, h[1], SoundEvents.ITEM_LEAD_UNTIED, SoundCategory.NEUTRAL, 0.8f, 1.0f);
		c.situationEvent(CaravanChatter.Situation.CAMP_PITCHED);
		tell(world, c, msg("monte", "Le camp est monté : la caravane ne bouge plus. Montez sur le banc pour lever le camp."));
		MedievalShips.LOGGER.debug("Caravan camp pitched by {} (side {})", player.getGameProfile().name(), side);
		return null;
	}

	/** The side of the awning: the one whose poles, awning and fire stand on clear ground (the left when both do). */
	private int chooseSide(ServerWorld world, CaravanEntity c) {
		int best = 1, bestScore = Integer.MIN_VALUE;
		for (int side : new int[] {1, -1}) {
			CaravanCamp.Layout l = CaravanCamp.layout(c.spec().boxes(), c.spec().hitch(), c.spec().shaftLength(), side);
			double mid = (l.wallX() + l.frontX()) / 2;
			double[][] pts = {{l.frontX(), l.z0()}, {l.frontX(), l.z1()}, {mid, l.zMid()}, {l.fireX(), l.fireZ()}, {l.frontX(), l.zMid()}};
			int score = 0;
			for (double[] p : pts) {
				double[] w = c.pose().toWorld(p[0], 0, p[1]);
				double g = groundAt(world, w[0], w[2], c.getY());
				if (!Double.isNaN(g) && Math.abs(g - c.getY()) < 1.2) {
					score += 2;
				} else if (!Double.isNaN(g)) {
					score++;
				}
			}
			if (score > bestScore) {
				bestScore = score;
				best = side;
			}
		}
		return best;
	}

	/** Server: the camp folds (the awning rolled up, the fire out, the horse back in the shafts). */
	void fold(ServerWorld world, CaravanEntity c, String reason) {
		if (!state.active() || state.phase() == CaravanCamp.FOLDING) {
			return;
		}
		wakeAll(world, c);
		standUp1492(c); // 1.49.2 (équipe B): those sitting at the camp get up, its lantern's light goes out
		lampOff(world);
		if (fire != null) {
			putOut(world, c, true);
		}
		state = state.withPhase(CaravanCamp.FOLDING, world.getTime()).withCocher(false);
		if (stage == FREE || stage == OUT) {
			stage = RETURN;
			target = null;
			viaDone = false;
		}
		lastFold = reason;
		folded++;
		sync(c);
		c.situationEvent(CaravanChatter.Situation.CAMP_FOLD);
		if (!"reglage".equals(reason)) {
			tell(world, c, "loin".equals(reason) ? msg("repli_loin", "Vous vous éloignez : votre caravane lève le camp.")
					: msg("repli", "La caravane lève le camp…"));
		}
	}

	/** Server: a whistle while it camps: the camp folds (the call, if any, goes on once the horse is hitched). */
	void whistled(CaravanEntity c) {
		if (state.active() && c.getEntityWorld() instanceof ServerWorld world) {
			fold(world, c, "sifflet");
		}
	}

	/** Server: a call started while it camps waits for the horse to be hitched: true when it waits. */
	boolean deferCall(CaravanEntity c) {
		if (!state.active()) {
			return false;
		}
		callAfter = true;
		return true;
	}

	/** Server: the camp folded, the horse in the shafts: back on the road. */
	private void finish(ServerWorld world, CaravanEntity c) {
		state = CaravanCamp.State.OFF;
		stage = HITCHED;
		out = false;
		activity = CaravanCamp.IDLE;
		target = null;
		sync(c);
		double[] h = c.horseWorldXZ();
		world.playSound(null, h[0], c.getY() + 1.2, h[1], SoundEvents.ITEM_LEAD_TIED, SoundCategory.NEUTRAL, 0.8f, 1.0f);
		tell(world, c, msg("leve", "Le camp est levé : le cheval est attelé."));
		if (callAfter) {
			callAfter = false;
			ServerPlayerEntity owner = owner(world, c);
			if (owner != null && owner.getEntityWorld() == world) {
				c.startCall(owner);
			}
		}
	}

	/** Server: everything taken back at once (dismissed, removed, unloaded, its owner gone, the server stopping). */
	void clear(ServerWorld world, CaravanEntity c) {
		if (!state.active() && fire == null && lampCell == CaravanLanternLight.NONE) {
			return;
		}
		wakeAll(world, c);
		standUp1492(c); // 1.49.2 (équipe B)
		lampOff(world);
		if (fire != null) {
			putOut(world, c, true);
		}
		state = CaravanCamp.State.OFF;
		stage = HITCHED;
		out = false;
		target = null;
		callAfter = false;
		sync(c);
	}

	// ------------------------------------------------------------------ each tick (server)

	/**
	 * Server, each tick of a caravan, after its driver's, its call's, its route's inputs: the camp's life; while it stands
	 * the team does not move (the input given back is none).
	 */
	CaravanMotion.Input tick(ServerWorld world, CaravanEntity c, CaravanSettings cs, boolean driven, @Nullable Entity driver, CaravanMotion.Input input) {
		if (!state.active()) {
			return input;
		}
		long now = world.getTime();
		CaravanCamp.Layout l = layout(c, state.side());
		if (state.cocherAtFire() && c.driver() == null) {
			state = state.withCocher(false); // he got up
		}
		ServerPlayerEntity owner = owner(world, c);
		if (state.phase() != CaravanCamp.FOLDING) {
			String why = null;
			if (!cs.camp) {
				why = "reglage";
			} else if (owner == null || owner.getEntityWorld() != world || CaravanCamp.tooFar(owner.getX() - c.getX(), owner.getZ() - c.getZ())) {
				why = "loin";
			} else if (driven) {
				why = "banc";
			} else if (moving(input)) {
				why = "depart";
			}
			if (why != null) {
				fold(world, c, why);
			}
		} else if (driven && driver instanceof ServerPlayerEntity p && now % 30 == 0 && keys(p)) {
			p.sendMessage(msg("patience", "Patience : le cheval n'est pas encore attelé.").copy().formatted(Formatting.YELLOW), true);
		}
		int e = state.elapsed(now);
		switch (state.phase()) {
			case CaravanCamp.PITCHING -> {
				if (e >= CaravanCamp.PITCH_TICKS) {
					state = state.withPhase(CaravanCamp.UP, now);
					fireRetry = 0;
				}
			}
			case CaravanCamp.UP -> {
				if (fire == null && cs.campFire && --fireRetry <= 0) {
					fireRetry = 100;
					light(world, c, l, owner);
				} else if (fire != null && !cs.campFire) {
					putOut(world, c, true);
				}
				if (fire != null && now % 40 == 0 && !ours(world, fire)) {
					forget(world, c); // gone (an explosion, lava): forgotten, never touched
				}
				life(world, c, cs, now);
				furnitureTick(world, c, cs, now); // 1.49.2 (équipe B): the settings, the seats left, the lantern's light
			}
			case CaravanCamp.FOLDING -> {
				if (fire != null) {
					putOut(world, c, true);
				}
				if (e >= CaravanCamp.FOLD_MAX_TICKS && stage != HITCHED) {
					stage = HITCHED; // whatever stopped it: back in the shafts
					out = false;
				}
			}
			default -> {
			}
		}
		horseTick(world, c, l);
		if (state.phase() == CaravanCamp.FOLDING && stage == HITCHED && e >= CaravanCamp.FOLD_AWNING_TICKS) {
			finish(world, c);
			return input;
		}
		sync(c);
		return CaravanMotion.Input.NONE;
	}

	/** Does an input set the team off (the route, "suis-moi", a call)? */
	private static boolean moving(CaravanMotion.Input in) {
		return in != null && in != CaravanMotion.Input.NONE && (in.throttle() != 0 || !Double.isNaN(in.target()) && Math.abs(in.target()) > 1e-3);
	}

	private static boolean keys(ServerPlayerEntity p) {
		return p.getPlayerInput().forward() || p.getPlayerInput().backward();
	}

	@Nullable
	private static ServerPlayerEntity owner(ServerWorld world, CaravanEntity c) {
		return c.owner() == null ? null : world.getServer().getPlayerManager().getPlayer(c.owner());
	}

	/** The words of the camp in its owner's action bar (and the cocher's, when another). */
	private static void tell(ServerWorld world, CaravanEntity c, Text t) {
		ServerPlayerEntity owner = owner(world, c);
		if (owner != null) {
			owner.sendMessage(t.copy().formatted(Formatting.GOLD), true);
		}
		if (c.driver() instanceof ServerPlayerEntity d && d != owner) {
			d.sendMessage(t.copy().formatted(Formatting.GOLD), true);
		}
	}

	private void sync(CaravanEntity c) {
		long h = out ? new CaravanCamp.Horse(hx, hy, hz, (float) hyaw, activity, true).pack() : CaravanCamp.Horse.IN.pack();
		c.campSync149(state.pack(), CaravanCampProps.withPlaces(h, places)); // 1.49.2 (équipe B): who sits where at the camp
	}

	/** The camp's life: the food on the fire, the evening, the cocher's airs. */
	private void life(ServerWorld world, CaravanEntity c, CaravanSettings cs, long now) {
		if (fire != null && now % 20 == 0 && world.getBlockEntity(fire) instanceof CampfireBlockEntity be) {
			int n = 0;
			for (ItemStack s : be.getItemsBeingCooked()) {
				if (!s.isEmpty()) {
					n++;
				}
			}
			if (n > lastCooking) {
				c.situationEvent(CaravanChatter.Situation.CAMP_COOKING);
			}
			lastCooking = n;
		}
		if (now % 400 == 200 && world.isNight()) {
			c.situationEvent(CaravanChatter.Situation.CAMP_EVENING);
		}
		if (state.cocherAtFire() && cs.driverWhistles && --airIn <= 0) {
			airIn = 1200 + rng.nextInt(1800);
			CaravanChatter.Line l = c.chatterLine();
			boolean busy = c.airPlaying() || !l.silent() && world.getTime() - c.chatterStart() < l.ticks();
			if (!busy) {
				c.forceChatter(cs.fullTunes ? CaravanChatter.AIR : CaravanChatter.TUNE, -1);
			}
		}
	}

	// ------------------------------------------------------------------ the horse (server)

	private void horseTick(ServerWorld world, CaravanEntity c, CaravanCamp.Layout l) {
		if (stage == HITCHED) {
			out = false;
			activity = CaravanCamp.IDLE;
			return;
		}
		harnessArt = c.harnessArticulation149(1f); // the harness where it is (the clients draw the same)
		double[] harness = CaravanMotion.horseLocal(c.spec(), harnessArt);
		double[] clear = CaravanCamp.clearPoint(l, harness, harnessArt);
		if (!out) {
			out = true;
			hx = harness[0];
			hz = harness[1];
			hyaw = harnessArt;
		}
		switch (stage) {
			case OUT -> {
				if (step(world, c, clear[0], clear[1])) {
					stage = state.phase() == CaravanCamp.FOLDING ? RETURN : FREE;
					target = null;
					stay = 10;
				}
			}
			case FREE -> {
				if (state.phase() == CaravanCamp.FOLDING) {
					stage = RETURN;
					viaDone = false;
					break;
				}
				free(world, c, l);
			}
			case RETURN -> {
				if (!viaDone && !CaravanCamp.wayClear(l, hx, hz, clear[0], clear[1])) {
					double[] via = CaravanCamp.waypoint(l); // the body in the way: round it by the stake first
					if (step(world, c, via[0], via[1])) {
						viaDone = true;
					}
					break;
				}
				viaDone = true;
				if (step(world, c, clear[0], clear[1])) {
					stage = TURN;
				}
			}
			case TURN -> {
				activity = CaravanCamp.IDLE;
				hyaw = CaravanCamp.turn(hyaw, harnessArt);
				if (CaravanCamp.facing(hyaw, harnessArt)) {
					hyaw = harnessArt;
					stage = BACKING;
				}
			}
			case BACKING -> {
				activity = CaravanCamp.BACK;
				double[] b = CaravanCamp.back(hx, hz, harness[0], harness[1]);
				hx = b[0];
				hz = b[1];
				if (b[2] == 0) {
					stage = HITCHED;
					out = false;
					activity = CaravanCamp.IDLE;
				}
			}
			default -> {
			}
		}
		double[] w = c.pose().toWorld(hx, 0, hz);
		double g = groundAt(world, w[0], w[2], c.getY() + hy);
		if (!Double.isNaN(g)) {
			hy += (MathHelper.clamp(g - c.getY(), -2.5, 2.5) - hy) * 0.35;
		}
	}

	/** One step of walking to (x, z): true when there. Walking straight through (the way was looked at when chosen). */
	private boolean step(ServerWorld world, CaravanEntity c, double x, double z) {
		double[] w = CaravanCamp.walk(hx, hz, hyaw, x, z, CaravanCamp.WALK_SPEED);
		hx = w[0];
		hz = w[1];
		hyaw = w[2];
		activity = w[3] > 0 ? CaravanCamp.WALK : CaravanCamp.IDLE;
		return w[3] == 0 && Math.hypot(hx - x, hz - z) < 1e-6;
	}

	/** Free on its lead: it walks to a place, grazes or drinks there a while, idles, goes elsewhere. */
	private void free(ServerWorld world, CaravanEntity c, CaravanCamp.Layout l) {
		if (target == null) {
			activity = CaravanCamp.IDLE;
			if (stay > 0) {
				stay--;
				return;
			}
			double[] f = fireLocal(c);
			List<CaravanCampProps.Prop> furniture = props(c); // 1.49.2 (équipe B): its hay and its trough, now and then
			double[] hitched = CaravanMotion.horseLocal(c.spec(), harnessArt); // 1.49.2 (équipe B): where it is hitched, its shafts as they are
			target = meal1492(l, furniture, hitched);
			if (target == null) {
				target = CaravanCamp.pick(l, ground(world, c), rng, hx, hz, f[0], f[2], furniture, hitched);
			}
			arrived = false;
			if (target == null) {
				stay = 60;
				return;
			}
		}
		if (!arrived) {
			double before = hy;
			double[] next = CaravanCamp.walk(hx, hz, hyaw, target.x(), target.z(), CaravanCamp.WALK_SPEED);
			double[] w = c.pose().toWorld(next[0], 0, next[1]);
			double g = groundAt(world, w[0], w[2], c.getY() + before);
			if (next[3] > 0 && (Double.isNaN(g) || Math.abs(g - c.getY() - before) > 1.1)) {
				target = null; // a wall, a hole, water on the way: somewhere else
				stay = 20;
				activity = CaravanCamp.IDLE;
				return;
			}
			if (step(world, c, target.x(), target.z())) {
				arrived = true;
				arrivedAt1492(target); // 1.49.2 (équipe B): the gametest's meals at the hay and the trough
				stay = switch (target.activity()) {
					case CaravanCamp.GRAZE -> 140 + rng.nextInt(200);
					case CaravanCamp.DRINK -> 70 + rng.nextInt(60);
					default -> 60 + rng.nextInt(100);
				};
				if (testMeal != 0 || mealNext != 0) {
					stay = Math.min(stay, 10); // 1.49.2 (équipe B): on its way to its hay or its trough (the gametest's, or by the stake): soon on
				}
			}
			return;
		}
		// facing the water (1.49.2, équipe B: the hay, the trough too)
		if (!Double.isNaN(target.faceYaw()) && !CaravanCamp.facing(hyaw, target.faceYaw())) {
			hyaw = CaravanCamp.turn(hyaw, target.faceYaw());
			activity = CaravanCamp.IDLE;
			return;
		}
		activity = target.activity();
		if (activity == CaravanCamp.GRAZE && stay % 70 == 0) {
			double[] w = c.pose().toWorld(hx, hy, hz);
			world.playSound(null, w[0], w[1] + 0.6, w[2], SoundEvents.ENTITY_HORSE_EAT, SoundCategory.NEUTRAL, 0.45f, 0.95f + rng.nextFloat() * 0.1f);
		}
		if (--stay <= 0) {
			target = null;
			stay = 20 + rng.nextInt(60);
			activity = CaravanCamp.IDLE;
		}
	}

	/** The world about the camp for {@link CaravanCamp#pick}: heights from the body's, grass, water. */
	private static CaravanCamp.Ground ground(ServerWorld world, CaravanEntity c) {
		ShipPose p = c.pose();
		double base = c.getY();
		return new CaravanCamp.Ground() {
			@Override
			public double height(double x, double z) {
				double[] w = p.toWorld(x, 0, z);
				double g = groundAt(world, w[0], w[2], base);
				return Double.isNaN(g) ? g : g - base;
			}

			@Override
			public boolean grass(double x, double z) {
				double[] w = p.toWorld(x, 0, z);
				double g = groundAt(world, w[0], w[2], base);
				if (Double.isNaN(g)) {
					return false;
				}
				BlockPos top = BlockPos.ofFloored(w[0], g - 0.01, w[2]);
				BlockState s = world.getBlockState(top), above = world.getBlockState(top.up());
				return s.isOf(Blocks.GRASS_BLOCK) || s.isOf(Blocks.MOSS_BLOCK) || above.isOf(Blocks.SHORT_GRASS) || above.isOf(Blocks.TALL_GRASS)
						|| above.isOf(Blocks.FERN);
			}

			@Override
			public double water(double x, double z) {
				double[] w = p.toWorld(x, 0, z);
				double g = groundAt(world, w[0], w[2], base);
				if (Double.isNaN(g)) {
					return Double.NaN;
				}
				for (int i = 0; i < 8; i++) {
					double a = i * Math.PI / 4, lx = x + Math.cos(a) * 1.6, lz = z + Math.sin(a) * 1.6;
					double[] q = p.toWorld(lx, 0, lz);
					for (int dy = 0; dy >= -1; dy--) {
						FluidState f = world.getFluidState(BlockPos.ofFloored(q[0], g - 0.5 + dy, q[2]));
						if (f.isIn(net.minecraft.registry.tag.FluidTags.WATER)) {
							return ShipPose.yawOf(lx - x, lz - z);
						}
					}
				}
				return Double.NaN;
			}
		};
	}

	/**
	 * The top of the ground a horse can stand on at (x, z) about the height {@code aroundY}: the first block with a
	 * collision under two free ones (looked at from two blocks above down to three under); NaN for water, a wall, a hole,
	 * an unloaded chunk.
	 */
	static double groundAt(ServerWorld world, double wx, double wz, double aroundY) {
		int x = MathHelper.floor(wx), z = MathHelper.floor(wz), top = MathHelper.floor(aroundY) + 2;
		if (!world.isChunkLoaded(x >> 4, z >> 4)) {
			return Double.NaN;
		}
		BlockPos.Mutable p = new BlockPos.Mutable();
		for (int y = top; y >= top - 5; y--) {
			p.set(x, y, z);
			BlockState s = world.getBlockState(p);
			if (!s.getFluidState().isEmpty()) {
				return Double.NaN;
			}
			VoxelShape shape = s.getCollisionShape(world, p);
			if (!shape.isEmpty()) {
				return y > top - 2 ? Double.NaN : y + shape.getMax(Direction.Axis.Y);
			}
		}
		return Double.NaN;
	}

	// ------------------------------------------------------------------ the fire (server)

	/** Registers the fires' cleanup, their protection, the seat by the fire and the night in the caravan. */
	static void register() {
		ServerLifecycleEvents.SERVER_STARTED.register(CaravanBivouac::fires);
		// 1.49.2 (équipe B): a click on a piece of the camp's furniture
		PayloadTypeRegistry.playC2S().register(CampUsePayload.ID, CampUsePayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(CampUsePayload.ID, (payload, context) -> use(context.player(), payload.entity(), payload.prop()));
		ServerLifecycleEvents.SERVER_STOPPED.register(server -> {
			if (firesServer == server) {
				fires = null;
				firesServer = null;
			}
		});
		ServerTickEvents.END_SERVER_TICK.register(server -> {
			if (server.getTicks() % CaravanLanternLight.CHECK_TICKS == 20) {
				cleanup(server);
			}
		});
		PlayerBlockBreakEvents.BEFORE.register((world, player, pos, s, blockEntity) -> {
			if (world instanceof ServerWorld sw && held(sw, pos)) {
				player.sendMessage(msg("feu_protege", "C'est le feu du camp : il s'éteindra quand le camp sera levé.").copy().formatted(Formatting.YELLOW),
						true);
				return false;
			}
			return true;
		});
		UseBlockCallback.EVENT.register((player, world, hand, hit) -> {
			if (world.isClient() || hand != Hand.MAIN_HAND || !player.getMainHandStack().isEmpty() || player.hasVehicle() || player.isSneaking()
					|| !(world instanceof ServerWorld sw) || !(player instanceof ServerPlayerEntity sp) || !held(sw, hit.getBlockPos())) {
				return ActionResult.PASS;
			}
			CaravanEntity c = campOfFire(sw, hit.getBlockPos());
			return c == null ? ActionResult.PASS : c.bivouac149().sitByFire(c, sp);
		});
		EntitySleepEvents.ALLOW_BED.register((entity, pos, s, vanilla) -> {
			if (vanilla || !(entity instanceof PlayerEntity)) {
				return ActionResult.PASS;
			}
			return campingAt(entity.getEntityWorld(), pos) != null ? ActionResult.SUCCESS : ActionResult.PASS;
		});
		EntitySleepEvents.MODIFY_SLEEPING_DIRECTION.register((entity, pos, dir) -> {
			if (dir != null) {
				return dir;
			}
			CaravanEntity c = campingAt(entity.getEntityWorld(), pos);
			return c == null ? null : Direction.fromHorizontalDegrees(c.getYaw());
		});
		EntitySleepEvents.MODIFY_WAKE_UP_POSITION.register((entity, pos, s, wakeUpPos) -> {
			if (wakeUpPos != null || entity.getEntityWorld().isClient()) {
				return wakeUpPos;
			}
			CaravanEntity c = campingAt(entity.getEntityWorld(), pos);
			return c == null ? wakeUpPos : c.bivouac149().wakeSpot(c, entity, pos);
		});
	}

	/** The server's ledger of fires (read from its caravans' data the first time: every fire saved then is an orphan). */
	static CaravanLanternLight.Ledger fires(MinecraftServer server) {
		if (fires == null || firesServer != server) {
			CaravanData data = CaravanData.get(server);
			fires = new CaravanLanternLight.Ledger(data.campFires149(), data::markDirty);
			firesServer = server;
			int n = fires.size();
			if (n > 0) {
				MedievalShips.LOGGER.info("Caravans: {} campfire(s) of the camps left by the last run, taken back as their chunks load", n);
			}
		}
		return fires;
	}

	/** Takes back the fires no camp holds whose chunk is loaded (still a campfire there; its food dropped by the game). */
	static void cleanup(MinecraftServer server) {
		CaravanLanternLight.Ledger l = fires;
		if (l == null || firesServer != server || !l.hasOrphans()) {
			return;
		}
		for (ServerWorld world : server.getWorlds()) {
			String dim = world.getRegistryKey().getValue().toString();
			if (!l.dimensions().contains(dim)) {
				continue;
			}
			for (long[] o : l.orphans(dim, cell -> world.isChunkLoaded(CaravanLanternLight.x(cell) >> 4, CaravanLanternLight.z(cell) >> 4),
					CLEANUP_BATCH)) {
				BlockPos pos = pos(o[0]);
				if (ours(world, pos)) {
					remove(world, pos);
					cleaned++;
				}
				l.removed(dim, o[0]);
			}
		}
	}

	private static BlockPos pos(long cell) {
		return new BlockPos(CaravanLanternLight.x(cell), CaravanLanternLight.y(cell), CaravanLanternLight.z(cell));
	}

	private static long cell(BlockPos p) {
		return CaravanLanternLight.pack(p.getX(), p.getY(), p.getZ());
	}

	/** Is this block a camp's fire (held by a camp now)? */
	static boolean held(ServerWorld world, BlockPos pos) {
		CaravanLanternLight.Ledger l = fires;
		return l != null && firesServer == world.getServer() && l.held(world.getRegistryKey().getValue().toString(), cell(pos));
	}

	/** Is the fire set at {@code pos} still there (a campfire)? */
	static boolean ours(ServerWorld world, BlockPos pos) {
		return world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4) && world.getBlockState(pos).getBlock() instanceof CampfireBlock;
	}

	/** The campfire of {@code pos} gone, plain air again (its water if a bucket was emptied in it), the fluids about it flowing. */
	private static void remove(ServerWorld world, BlockPos pos) {
		BlockState s = world.getBlockState(pos);
		boolean wet = s.contains(CampfireBlock.WATERLOGGED) && s.get(CampfireBlock.WATERLOGGED);
		world.setBlockState(pos, wet ? Blocks.WATER.getDefaultState() : Blocks.AIR.getDefaultState(), FLAGS);
		if (wet) {
			world.scheduleFluidTick(pos, Fluids.WATER, Fluids.WATER.getTickRate(world));
		}
		for (Direction d : Direction.values()) {
			BlockPos n = pos.offset(d);
			FluidState f = world.getFluidState(n);
			if (!f.isEmpty()) {
				world.scheduleFluidTick(n, f.getFluid(), f.getFluid().getTickRate(world));
			}
		}
	}

	/** Lights the camp's fire at its place or the nearest free cell about it (plain air on a full block, allowed). */
	private void light(ServerWorld world, CaravanEntity c, CaravanCamp.Layout l, @Nullable ServerPlayerEntity owner) {
		ShipPose p = c.pose();
		double[] w = p.toWorld(l.fireX(), 0, l.fireZ());
		int bx = MathHelper.floor(w[0]), bz = MathHelper.floor(w[2]), by = MathHelper.floor(c.getY());
		BlockPos.Mutable at = new BlockPos.Mutable();
		for (int[] d : SPOTS) {
			for (int dy = 2; dy >= -3; dy--) {
				at.set(bx + d[0], by + dy, bz + d[1]);
				if (fireSpot(world, at, owner, c, l)) {
					place(world, c, at.toImmutable());
					return;
				}
			}
		}
	}

	private boolean fireSpot(ServerWorld world, BlockPos pos, @Nullable ServerPlayerEntity owner, CaravanEntity c, CaravanCamp.Layout l) {
		if (!world.isInBuildLimit(pos) || !world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4)) {
			return false;
		}
		if (owner != null && !world.canEntityModifyAt(owner, pos)) {
			return false;
		}
		BlockState s = world.getBlockState(pos);
		if (!CaravanLanternLight.placeable(Registries.BLOCK.getId(s.getBlock()).toString(), !s.getFluidState().isEmpty())) {
			return false;
		}
		BlockPos below = pos.down();
		if (!world.getBlockState(below).isSideSolidFullSquare(world, below, Direction.UP)) {
			return false;
		}
		double[] loc = c.pose().toLocal(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
		if (l.inBody(loc[0], loc[2], 0.6) || l.underAwning(loc[0], loc[2], 0.3) || out && Math.hypot(loc[0] - hx, loc[2] - hz) < 1.8) {
			return false;
		}
		if (onFurniture(c, loc[0], loc[2])) {
			return false; // 1.49.2 (équipe B): nor on the camp's furniture (the cot, the table, the barrels...)
		}
		return world.getOtherEntities(null, new Box(pos)).isEmpty();
	}

	private void place(ServerWorld world, CaravanEntity c, BlockPos pos) {
		BlockState fireState = Blocks.CAMPFIRE.getDefaultState().with(CampfireBlock.FACING, Direction.fromHorizontalDegrees(c.getYaw()))
				.with(CampfireBlock.LIT, true).with(CampfireBlock.SIGNAL_FIRE, false).with(CampfireBlock.WATERLOGGED, false);
		if (!world.setBlockState(pos, fireState, FLAGS)) {
			return;
		}
		fire = pos;
		fireDim = world.getRegistryKey().getValue().toString();
		fires(world.getServer()).placed(fireDim, cell(pos), 1);
		state = state.withFire(true, pos.getX() - MathHelper.floor(c.getX()), pos.getY() - MathHelper.floor(c.getY()),
				pos.getZ() - MathHelper.floor(c.getZ()));
		firesLit++;
		lastCooking = 0;
		world.playSound(null, pos, SoundEvents.ITEM_FIRECHARGE_USE, SoundCategory.BLOCKS, 0.6f, 1.2f);
		c.situationEvent(CaravanChatter.Situation.CAMP_FIRE);
	}

	/** The fire is gone by itself (an explosion, lava): forgotten, never touched. */
	private void forget(ServerWorld world, CaravanEntity c) {
		if (fire != null) {
			fires(world.getServer()).removed(fireDim, cell(fire));
			fire = null;
			state = state.withFire(false, 0, 0, 0);
		}
	}

	/**
	 * Puts the fire out: its food goes to its owner's trunk ({@code toTrunk}), what does not fit falls by the fire; the
	 * block plain air again. Its chunk unloaded: left to the cleanup (the game drops its food then).
	 */
	private void putOut(ServerWorld world, CaravanEntity c, boolean toTrunk) {
		BlockPos pos = fire;
		if (pos == null) {
			return;
		}
		fire = null;
		state = state.withFire(false, 0, 0, 0);
		CaravanLanternLight.Ledger l = fires(world.getServer());
		long cell = cell(pos);
		if (!world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4)) {
			l.orphaned(fireDim, cell);
			return;
		}
		if (ours(world, pos)) {
			List<ItemStack> food = new ArrayList<>();
			if (world.getBlockEntity(pos) instanceof CampfireBlockEntity be) {
				DefaultedList<ItemStack> items = be.getItemsBeingCooked();
				for (int i = 0; i < items.size(); i++) {
					if (!items.get(i).isEmpty()) {
						food.add(items.get(i).copy());
						items.set(i, ItemStack.EMPTY);
					}
				}
				be.markDirty();
			}
			remove(world, pos);
			firesOut++;
			world.playSound(null, pos, SoundEvents.BLOCK_FIRE_EXTINGUISH, SoundCategory.BLOCKS, 0.5f, 1.0f);
			world.spawnParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, pos.getX() + 0.5, pos.getY() + 0.4, pos.getZ() + 0.5, 4, 0.15, 0.1, 0.15, 0.01);
			keep(world, c, pos, food, toTrunk);
		}
		l.removed(fireDim, cell);
	}

	/** The food taken off the fire: into the trunk (the setting {@code trunk} on), the rest dropped by the fire. */
	private static void keep(ServerWorld world, CaravanEntity c, BlockPos pos, List<ItemStack> food, boolean toTrunk) {
		if (food.isEmpty()) {
			return;
		}
		boolean dropped = false;
		SimpleInventory trunk = toTrunk && CaravanTrunk.enabled() && c.owner() != null ? CaravanTrunk.of(world.getServer(), c.owner()) : null;
		for (ItemStack s : food) {
			ItemStack rest = trunk == null ? s : trunk.addStack(s);
			foodsKept += s.getCount() - rest.getCount();
			if (!rest.isEmpty()) {
				ItemEntity item = new ItemEntity(world, pos.getX() + 0.5, pos.getY() + 0.3, pos.getZ() + 0.5, rest);
				item.setToDefaultPickupDelay();
				world.spawnEntity(item);
				dropped = true;
			}
		}
		if (trunk != null) {
			trunk.markDirty();
			tell(world, c, dropped ? msg("vivres_sol", "La malle est pleine : des vivres sont restés au sol, près du feu.")
					: msg("vivres", "Les vivres du feu sont rangés dans la malle."));
		}
	}

	/** The camp whose fire is at {@code pos}, or null. */
	@Nullable
	static CaravanEntity campOfFire(ServerWorld world, BlockPos pos) {
		for (CaravanEntity c : world.getEntitiesByClass(CaravanEntity.class, new Box(pos).expand(12), e -> !e.isRemoved())) {
			if (pos.equals(c.bivouac149().fire)) {
				return c;
			}
		}
		return null;
	}

	/** The owner's (or an allowed player's) empty hand on the fire: he sits by it (the cocher's place). */
	ActionResult sitByFire(CaravanEntity c, ServerPlayerEntity sp) {
		if (state.phase() != CaravanCamp.UP || !CaravanManager.mayBoard(c, sp)) {
			return ActionResult.PASS;
		}
		if (c.driver() != null) {
			sp.sendMessage(msg("feu_pris", "Quelqu'un est déjà assis près du feu.").copy().formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		state = state.withCocher(true);
		sync(c);
		if (!c.board(sp, CaravanSpec.DRIVER)) {
			state = state.withCocher(false);
			sync(c);
			return ActionResult.PASS;
		}
		sp.sendMessage(msg("assis", "Vous vous asseyez près du feu.").copy().formatted(Formatting.GOLD), true);
		return ActionResult.SUCCESS;
	}

	/** Where the cocher stands up from the fire: beside his log, away from the fire; null when not by the fire. */
	@Nullable
	Vec3d dismountFromFire(CaravanEntity c, LivingEntity passenger) {
		CaravanCamp.State s = state(c);
		// 1.49.2 (équipe B): up from a stool, a log, the cot (the seat he left: he is no longer on it)
		int left = c.seatOf(passenger) >= 0 ? c.seatOf(passenger) : c.campLastSeat1492(passenger);
		if (s.active() && left >= 1) {
			return standingBeside(c, s, passenger, left);
		}
		if (!s.active() || !s.cocherAtFire() || left != CaravanSpec.DRIVER) {
			return null;
		}
		CaravanSpec.Seat seat = fireSeat(c);
		double[] w = c.pose().toWorld(seat.x(), seat.y(), seat.z() - 0.7);
		double ground = c.getY() + seat.y() - SEAT_HEIGHT;
		return Seats.standingSpot(c.getEntityWorld(), passenger, w[0], ground + 1.6, w[2], c.getYaw() + seat.yaw(), ground);
	}

	// ------------------------------------------------------------------ the night in the caravan (server)

	/**
	 * Server: a click on a camping caravan by a player who may board it: on its inside (not the bench), at night he lies
	 * down in it, by day he takes a seat inside (never the bench); null when not handled (the bench: the camp folds).
	 */
	@Nullable
	ActionResult interact(CaravanEntity c, ServerPlayerEntity sp) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		if (state.phase() != CaravanCamp.UP || !(c.getEntityWorld() instanceof ServerWorld world)) {
			return null;
		}
		Vec3d eye = sp.getEyePos(), look = sp.getRotationVec(1f);
		ShipPose p = c.pose();
		double[] e = p.toLocal(eye.x, eye.y, eye.z), d = p.dirToLocal(look.x, look.y, look.z);
		double z = CaravanCamp.hitZ(c.spec().boxes(), e[0], e[1], e[2], d[0], d[1], d[2], 8);
		if (Double.isNaN(z) || CaravanCamp.benchClick(z, c.spec().seat(CaravanSpec.DRIVER).z())) {
			return null; // the bench: the owner takes it (the camp folds)
		}
		boolean night = world.isNight() || world.isThundering();
		if (!night || !cs.campSleep) {
			// a seat inside, never the bench (the owner's click on the inside would fold the camp); none free: as usual
			int seat = c.campSeat149();
			if (seat < 0) {
				return null;
			}
			if (!c.board(sp, seat)) {
				return ActionResult.PASS;
			}
			CaravanManager.mounted(c, sp, seat);
			return ActionResult.SUCCESS;
		}
		if (world.getRegistryKey() != World.OVERWORLD) {
			sp.sendMessage(msg("sommeil_ailleurs", "On ne dort à la belle étoile que dans le monde normal.").copy().formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		Box around = new Box(c.getX() - 8, c.getY() - 5, c.getZ() - 8, c.getX() + 8, c.getY() + 5, c.getZ() + 8);
		if (!world.getEntitiesByClass(HostileEntity.class, around, m -> m.isAngryAt(world, sp)).isEmpty()) {
			sp.sendMessage(Text.translatable("block.minecraft.bed.not_safe"), true);
			return ActionResult.FAIL;
		}
		sleepers.removeIf(u -> !(world.getServer().getPlayerManager().getPlayer(u) instanceof ServerPlayerEntity q) || !q.isSleeping());
		if (sleepers.size() >= MAX_SLEEPERS) {
			sp.sendMessage(msg("sommeil_plein", "Il n'y a plus de place pour dormir dans la caravane.").copy().formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		CaravanCamp.Layout l = layout(c, state.side());
		double lz = l.zMid() - 0.6 + sleepers.size() * 1.2;
		double[] w = p.toWorld(0, l.floorY(), lz);
		BlockPos bed = BlockPos.ofFloored(w[0], Math.round(w[1] - 0.5625), w[2]);
		sleepers.add(sp.getUuid());
		sp.sleep(bed);
		world.updateSleepingPlayers();
		slept++;
		sp.sendMessage(msg("sommeil", "Vous vous allongez dans la caravane. Bonne nuit !").copy().formatted(Formatting.GOLD), true);
		c.situationEvent(CaravanChatter.Situation.CAMP_NIGHT);
		return ActionResult.SUCCESS;
	}

	/** Those lying in it get up (the camp folds or goes). */
	private void wakeAll(ServerWorld world, CaravanEntity c) {
		if (cotSleeper != null) {
			sleepers.add(cotSleeper); // 1.49.2 (équipe B): the one on the cot too
			cotSleeper = null;
		}
		for (UUID u : new ArrayList<>(sleepers)) {
			ServerPlayerEntity q = world.getServer().getPlayerManager().getPlayer(u);
			if (q != null && q.isSleeping() && q.getSleepingPosition().map(b -> campingAt(q.getEntityWorld(), b) == c).orElse(false)) {
				q.wakeUp(false, true);
			}
		}
		sleepers.clear();
	}

	/** Where a sleeper gets up: under the awning, on his feet. */
	Vec3d wakeSpot(CaravanEntity c, Entity who, BlockPos pos) {
		Vec3d cot1492 = cotWakeSpot(c, who, pos); // 1.49.2 (équipe B): beside the cot
		if (cot1492 != null) {
			return cot1492;
		}
		CaravanCamp.Layout l = layout(c, state(c).side());
		double x = l.wallX() + (l.frontX() - l.wallX()) * 0.45;
		double[] w = c.pose().toWorld(x, 0, l.zMid());
		Vec3d spot = Seats.standingSpot(c.getEntityWorld(), who, w[0], c.getY() + 1.6, w[2], c.getYaw(), c.getY());
		return spot != null ? spot : new Vec3d(w[0], c.getY(), w[2]);
	}

	/** The camping caravan a sleeping position is in (both sides: the clients keep their sleepers lying), or null. */
	@Nullable
	static CaravanEntity campingAt(World world, BlockPos pos) {
		for (CaravanEntity c : world.getEntitiesByClass(CaravanEntity.class, new Box(pos).expand(6), e -> !e.isRemoved())) {
			CaravanCamp.State s = c.bivouac149().state(c);
			if (s.phase() != CaravanCamp.UP && s.phase() != CaravanCamp.FOLDING) {
				continue;
			}
			CaravanCamp.Layout l = c.bivouac149().layout(c, s.side());
			double[] loc = c.pose().toLocal(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
			if (l.inBody(loc[0], loc[2], 0.9) || s.bed() && pos.equals(cotBlock(c, s))) { // 1.49.2 (équipe B): or on its cot
				return c;
			}
		}
		return null;
	}


	// ------------------------------------------------------------------ 1.49.2 (équipe B): the furniture

	/** Gametest: pieces clicked, players seated at the camp, laid on the cot, the horse's meals at its hay and drinks at its trough, the lantern's lights set and taken back. */
	static int propUses, campSeated, cotSlept, hayMeals, troughDrinks, lampsLit, lampsOut;

	/** Server, at the pitching: furnished (the setting {@code campProps}), with its cot ({@code campBed}) where it fits and a sleeper may lie. */
	private CaravanCamp.State furnish1492(ServerWorld world, CaravanEntity c, CaravanSettings cs, CaravanCamp.Layout l, CaravanCamp.State s) {
		if (!cs.campProps) {
			return s;
		}
		int[] b = cs.campBed ? CaravanCampProps.chooseBed(c.spec(), l, c.caravanType().id(), c.getX(), c.getY(), c.getZ(), c.getYaw()) : null;
		boolean bed = false;
		if (b != null) {
			BlockPos head = new BlockPos(MathHelper.floor(c.getX()) + b[0], MathHelper.floor(c.getY() + 0.4), MathHelper.floor(c.getZ()) + b[1]);
			bed = world.getBlockState(head).getCollisionShape(world, head).isEmpty() && world.getBlockState(head.up()).getCollisionShape(world, head.up()).isEmpty();
		}
		return s.withFurniture(true, bed, b == null ? 0 : b[0], b == null ? 0 : b[1]);
	}

	/** The camp's furniture as its state says (both sides), empty when it does not camp or is not furnished. */
	public List<CaravanCampProps.Prop> props(CaravanEntity c) {
		CaravanCamp.State s = state(c);
		if (!s.active() || !s.furnished()) {
			return List.of();
		}
		long key = s.withPhase(CaravanCamp.UP, 0).withCocher(false).pack();
		if (key != propsKey || c.getX() != propsX || c.getY() != propsY || c.getZ() != propsZ || c.getYaw() != propsYaw) {
			propsKey = key;
			propsX = c.getX();
			propsY = c.getY();
			propsZ = c.getZ();
			propsYaw = c.getYaw();
			props = furnish(c, s, s.fire(), fireLocal(c));
			seatProps = CaravanCampProps.seats(props);
		}
		return props;
	}

	/** The furniture of a camp's state with its fire at {@code fire} (the body's frame {x, ground, z}), or without it. */
	public List<CaravanCampProps.Prop> furnish(CaravanEntity c, CaravanCamp.State s, boolean withFire, double[] fire) {
		CaravanCamp.Layout l = layout(c, s.side());
		CaravanCampProps.Bed bed = s.bed() ? CaravanCampProps.bed(c.getX(), c.getY(), c.getZ(), c.getYaw(), s.bedDx(), s.bedDz()) : null;
		return CaravanCampProps.props(c.spec(), l, c.caravanType().id(), bed, withFire, fire[0], fire[1], fire[2], s.stakeDy8() / 8.0);
	}

	/** The solid boxes of the furniture while the camp stands (both sides; made once per furniture and pose), empty else. */
	public List<CaravanHull.OBox> propBoxes(CaravanEntity c) {
		CaravanCamp.State s = state(c);
		if (s.phase() != CaravanCamp.UP || !s.furnished()) {
			return List.of();
		}
		List<CaravanCampProps.Prop> list = props(c);
		List<CaravanHull.OBox> b = propBoxes;
		boolean kind = b instanceof CaravanHull.Solid;
		if (b == null || list != boxesOf || kind != CaravanHull.cached || c.getX() != boxesX || c.getY() != boxesY || c.getZ() != boxesZ
				|| c.getYaw() != boxesYaw) {
			boxesOf = list;
			boxesX = c.getX();
			boxesY = c.getY();
			boxesZ = c.getZ();
			boxesYaw = c.getYaw();
			b = propBoxes = CaravanCampProps.solidBoxes(list, c.pose());
		}
		return b;
	}

	/** The box about a camping caravan, its furniture and its horse on its lead (the collisions' broad phase), null when it does not camp. */
	@Nullable
	public Box broadBox(CaravanEntity c) {
		if (!active(c)) {
			return null;
		}
		Box own = c.getBoundingBox();
		if (broad == null || broadOf != own) {
			broadOf = own;
			broad = own.expand(9.0, 2.5, 9.0);
		}
		return broad;
	}

	/** The cot's head block (where its sleeper lies), from its state. */
	static BlockPos cotBlock(CaravanEntity c, CaravanCamp.State s) {
		return new BlockPos(MathHelper.floor(c.getX()) + s.bedDx(), MathHelper.floor(c.getY() + 0.4), MathHelper.floor(c.getZ()) + s.bedDz());
	}

	/** Where a passenger sits at the camp {x, y, z, yaw} (the body's frame) by his place, null when he has none (his seat inside). */
	@Nullable
	double[] placeAt(CaravanEntity c, CaravanCamp.State s, int place) {
		if (place == 0 || s.phase() != CaravanCamp.UP && s.phase() != CaravanCamp.FOLDING) {
			return null;
		}
		List<CaravanCampProps.Prop> list = props(c);
		if (place == CaravanCampProps.ON_COT) {
			CaravanCampProps.Prop cot = CaravanCampProps.find(list, CaravanCampProps.Kind.COT);
			return cot == null ? null : CaravanCampProps.sitting(cot, s.side());
		}
		int i = place - CaravanCampProps.FIRST_SEAT;
		return i >= 0 && i < seatProps.size() ? CaravanCampProps.sitting(seatProps.get(i), s.side()) : null;
	}

	/** The camp's seat of a passenger's seat of the caravan (1..4), null when he sits inside. */
	@Nullable
	private CaravanSpec.Seat placeSeat(CaravanEntity c, CaravanCamp.State s, int seat) {
		if (!s.active() || seat < 1) {
			return null;
		}
		double[] at = placeAt(c, s, CaravanCampProps.place(CaravanCampProps.places(c.campHorse149()), seat));
		return at == null ? null : new CaravanSpec.Seat(at[0], at[1], at[2], (float) at[3]);
	}

	/** Where a passenger gets up at the camp: beside his stool, log or cot (behind it, else aside), else out of the body away from the furniture. */
	@Nullable
	private Vec3d standingBeside(CaravanEntity c, CaravanCamp.State s, LivingEntity passenger, int seat) {
		World world = c.getEntityWorld();
		ShipPose p = c.pose();
		List<CaravanCampProps.Prop> list = props(c);
		int place = CaravanCampProps.place(CaravanCampProps.places(c.campHorse149()), seat);
		double[] at = placeAt(c, s, place);
		double ground = c.getY() + (place >= CaravanCampProps.FIRST_SEAT ? seatGround(place) : 0);
		if (!world.isClient() && place != 0) {
			places = CaravanCampProps.withPlace(places, seat, 0);
			sync(c);
		}
		if (at == null) {
			// from his seat inside: the usual spots, but not on a piece of the furniture
			if (list.isEmpty()) {
				return null;
			}
			for (double[] sp : CaravanSeating.dismountSpots(c.spec(), seat)) {
				if (CaravanCampProps.inTheWay(list, sp[0], sp[1], 0.35)) {
					continue;
				}
				double[] w = p.toWorld(sp[0], 0, sp[1]);
				Vec3d spot = Seats.standingSpot(world, passenger, w[0], c.getY() + 1.6, w[2], c.getYaw(), c.getY());
				if (spot != null && Math.abs(spot.y - c.getY()) < 2.5 && clearOfCamp(c, list, spot, passenger)) {
					return spot;
				}
			}
			return null;
		}
		// the game's standing spot is tried 0.85 from the point it is given, first along the yaw it is given: from the seat's
		// middle, turned each way in turn (behind it first, then its sides...), each spot found checked against the body and
		// the furniture (the game's blocks know neither)
		double[] w = p.toWorld(at[0], 0, at[2]);
		for (double turn : new double[] {180, 90, -90, 135, -135, 0, 45, -45}) {
			Vec3d spot = Seats.standingSpot(world, passenger, w[0], ground + 1.6, w[2], (float) (c.getYaw() + at[3] + turn), ground);
			if (spot != null && Math.abs(spot.y - ground) < 2.0 && clearOfCamp(c, list, spot, passenger)) {
				return spot;
			}
		}
		return null;
	}

	/** May one stand at {@code spot} (world, his feet): out of the body and of every solid piece of the furniture? */
	private boolean clearOfCamp(CaravanEntity c, List<CaravanCampProps.Prop> list, Vec3d spot, Entity who) {
		double half = who.getWidth() / 2 + 0.04, height = who.getHeight() - 0.1;
		if (CaravanHull.overlaps(c.solidBoxes(), spot.x, spot.y + 0.05, spot.z, half, height)
				|| CaravanHull.overlaps(CaravanCampProps.solidBoxes(list, c.pose()), spot.x, spot.y + 0.05, spot.z, half, height)) {
			return false;
		}
		double[] lp = c.pose().toLocal(spot.x, spot.y, spot.z);
		return !CaravanCampProps.inTheWay(list, lp[0], lp[2], who.getWidth() / 2);
	}

	/** The ground under a seat of the camp (the body's ground, or the fire's for its logs), from the body's. */
	private double seatGround(int place) {
		int i = place - CaravanCampProps.FIRST_SEAT;
		return i >= 0 && i < seatProps.size() ? seatProps.get(i).y() : 0;
	}

	/** Server: those sitting at the camp get up (each beside his seat). */
	private void standUp1492(CaravanEntity c) {
		if (places == 0) {
			return;
		}
		for (Entity e : new ArrayList<>(c.getPassengerList())) {
			int seat = c.seatOf(e);
			if (seat >= 1 && CaravanCampProps.place(places, seat) != 0) {
				e.stopRiding();
			}
		}
		places = 0;
		sync(c);
	}

	/** Server, each tick while the camp stands: the settings turned off, the places of those gone, the lantern's light. */
	private void furnitureTick(ServerWorld world, CaravanEntity c, CaravanSettings cs, long now) {
		if (state.furnished() && !cs.campProps) {
			wakeCot(world, c);
			standUp1492(c);
			state = state.withFurniture(false, false, 0, 0);
		} else if (state.bed() && !cs.campBed) {
			wakeCot(world, c);
			state = state.withFurniture(true, false, 0, 0);
		}
		if (places != 0) {
			for (int k = 1; k <= 4; k++) {
				int place = CaravanCampProps.place(places, k);
				if (place == 0) {
					continue;
				}
				if (!c.seatTaken(k)) {
					places = CaravanCampProps.withPlace(places, k, 0); // he is gone
				} else if (placeAt(c, state, place) == null) {
					// his seat is gone (the fire out, the cot taken away): he gets up
					for (Entity e : new ArrayList<>(c.getPassengerList())) {
						if (c.seatOf(e) == k) {
							e.stopRiding();
						}
					}
					places = CaravanCampProps.withPlace(places, k, 0);
				}
			}
		}
		if (cotSleeper != null && !(world.getServer().getPlayerManager().getPlayer(cotSleeper) instanceof ServerPlayerEntity q && q.isSleeping())) {
			cotSleeper = null;
		}
		lampTick(world, c, cs, now);
	}

	/** The one lying on the cot gets up. */
	private void wakeCot(ServerWorld world, CaravanEntity c) {
		if (cotSleeper == null) {
			return;
		}
		ServerPlayerEntity q = world.getServer().getPlayerManager().getPlayer(cotSleeper);
		cotSleeper = null;
		if (q != null && q.isSleeping()) {
			q.wakeUp(false, true);
		}
	}

	// ---- the lantern: a light block at it at night, with the 1.48.1 lights' safeguards (their ledger, their cleanup)

	private void lampTick(ServerWorld world, CaravanEntity c, CaravanSettings cs, long now) {
		boolean want = state.phase() == CaravanCamp.UP && state.furnished() && cs.lanternLight && CaravanLanterns.outsideLit(c.lightsPacked());
		int level = CaravanLanternLight.level(cs.lanternLightLevel);
		String dim = world.getRegistryKey().getValue().toString();
		if (!want || lampCell != CaravanLanternLight.NONE && (level != lampLevel || !dim.equals(lampDim))) {
			lampOff(world);
			if (!want) {
				return;
			}
		}
		if (lampCell != CaravanLanternLight.NONE) {
			if (now % CaravanLanternLight.CHECK_TICKS == 0 && !CaravanLanternLights.ours(world, pos(lampCell), lampLevel)) {
				CaravanLanternLights.ledger(world.getServer()).removed(lampDim, lampCell); // a player's block in its place: forgotten
				lampCell = CaravanLanternLight.NONE;
			}
			return;
		}
		if (now % 20 != 7) {
			return;
		}
		CaravanCampProps.Prop lantern = CaravanCampProps.find(props(c), CaravanCampProps.Kind.LANTERN);
		if (lantern == null) {
			return;
		}
		double[] w = c.pose().toWorld(lantern.x(), 1.5, lantern.z());
		ServerPlayerEntity owner = owner(world, c);
		BlockPos.Mutable at = new BlockPos.Mutable();
		long cell = CaravanLanternLight.choose(MathHelper.floor(w[0]), MathHelper.floor(w[1]), MathHelper.floor(w[2]),
				(x, y, z) -> lampFree(world, at.set(x, y, z), owner));
		if (cell == CaravanLanternLight.NONE || !world.setBlockState(pos(cell), CaravanLanternLights.light(level), CaravanLanternLights.FLAGS)) {
			return;
		}
		CaravanLanternLights.ledger(world.getServer()).placed(dim, cell, level);
		lampCell = cell;
		lampLevel = level;
		lampDim = dim;
		lampsLit++;
	}

	/** The lantern's light taken back (its chunk unloaded: left to the 1.48.1 cleanup). */
	private void lampOff(ServerWorld world) {
		long cell = lampCell;
		if (cell == CaravanLanternLight.NONE) {
			return;
		}
		lampCell = CaravanLanternLight.NONE;
		CaravanLanternLight.Ledger l = CaravanLanternLights.ledger(world.getServer());
		BlockPos pos = pos(cell);
		if (world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4)) {
			if (CaravanLanternLights.unlight(world, pos, lampLevel)) {
				lampsOut++;
			}
			l.removed(lampDim, cell);
		} else {
			l.orphaned(lampDim, cell);
		}
	}

	/** Plain air its owner may change, in a loaded chunk within the world's height (as the 1.48.1 lights). */
	private static boolean lampFree(ServerWorld world, BlockPos pos, @Nullable ServerPlayerEntity owner) {
		if (!world.isInBuildLimit(pos) || !world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4)) {
			return false;
		}
		if (owner != null && !world.canEntityModifyAt(owner, pos)) {
			return false;
		}
		BlockState s = world.getBlockState(pos);
		return CaravanLanternLight.placeable(Registries.BLOCK.getId(s.getBlock()).toString(), !s.getFluidState().isEmpty());
	}

	/** Gametest: the lantern's light block now, null when none. */
	@Nullable
	public BlockPos testLamp() {
		return lampCell == CaravanLanternLight.NONE ? null : pos(lampCell);
	}

	// ---- the fire and the horse about the furniture

	/** Would the fire stand on a piece of the furniture (the body's frame)? */
	private boolean onFurniture(CaravanEntity c, double x, double z) {
		for (CaravanCampProps.Prop p : props(c)) {
			if (!p.fire() && p.kind() != CaravanCampProps.Kind.RUG && p.kind() != CaravanCampProps.Kind.LINE && p.covers(x, z, 0.75)) {
				return true;
			}
		}
		return false;
	}

	/** Now and then (and when the gametest asks) its hay or its trough, when the way there is clear; null else. */
	@Nullable
	private CaravanCamp.Target meal1492(CaravanCamp.Layout l, List<CaravanCampProps.Prop> furniture, double[] hitched) {
		if (CaravanCampProps.find(furniture, CaravanCampProps.Kind.HAY) == null) {
			return null;
		}
		int want = testMeal != 0 ? testMeal : mealNext;
		mealNext = 0;
		if (want == 0) {
			double r = rng.nextDouble();
			want = r < 0.4 ? 1 : r < 0.62 ? 2 : 0;
		}
		if (want == 0) {
			return null;
		}
		double[] spot = want == 1 ? CaravanCampProps.eatSpot(l) : CaravanCampProps.drinkSpot(l);
		if (!mealWay(l, furniture, hitched, hx, hz, spot[0], spot[1])) {
			// by the stake's outer side first (from there the hay and the trough are in a straight line), the wish kept
			double[] via = CaravanCamp.waypoint(l);
			if (Math.hypot(hx - via[0], hz - via[1]) > 0.3 && mealWay(l, furniture, hitched, hx, hz, via[0], via[1])
					&& mealWay(l, furniture, hitched, via[0], via[1], spot[0], spot[1])) {
				mealNext = testMeal != 0 ? 0 : want;
				return new CaravanCamp.Target(via[0], via[1], CaravanCamp.IDLE, Double.NaN);
			}
			return null; // the gametest's wish kept: tried again from its next place
		}
		testMeal = 0;
		return meal = new CaravanCamp.Target(spot[0], spot[1], want == 1 ? CaravanCamp.GRAZE : CaravanCamp.DRINK, spot[2]);
	}

	/** May the horse walk straight from one point to another at the camp: out of the body and the awning, the furniture, away from where it is hitched? */
	private static boolean mealWay(CaravanCamp.Layout l, List<CaravanCampProps.Prop> furniture, double[] hitched, double x0, double z0, double x1,
			double z1) {
		return CaravanCamp.wayClear(l, x0, z0, x1, z1) && CaravanCampProps.wayClear(furniture, x0, z0, x1, z1, 0.3)
				&& CaravanCamp.hitchWayClear(hitched, x0, z0, x1, z1);
	}

	private void arrivedAt1492(CaravanCamp.Target t) {
		if (t != meal) {
			return;
		}
		meal = null;
		if (t.activity() == CaravanCamp.GRAZE) {
			hayMeals++;
		} else if (t.activity() == CaravanCamp.DRINK) {
			troughDrinks++;
		}
	}

	/** Gametest: the horse's next place is its hay (1) or its trough (2), at once. */
	public void testMeal(int which) {
		testMeal = which;
		target = null;
		stay = 0;
	}

	// ---- a click on a piece

	/** Server: a player's click on a piece of a caravan's camp ({@link CampUsePayload}): checked again here. */
	static void use(ServerPlayerEntity sp, int entity, int prop) {
		if (sp == null || !sp.isAlive() || sp.isSpectator() || !(sp.getEntityWorld() instanceof ServerWorld world)) {
			return;
		}
		Entity e = world.getEntityById(entity);
		if (e instanceof CaravanEntity c && !c.isRemoved()) {
			c.bivouac149().useProp(world, c, sp, prop);
		}
	}

	private void useProp(ServerWorld world, CaravanEntity c, ServerPlayerEntity sp, int index) {
		if (state.phase() != CaravanCamp.UP || !state.furnished()) {
			return;
		}
		List<CaravanCampProps.Prop> list = props(c);
		if (index < 0 || index >= list.size()) {
			return;
		}
		CaravanCampProps.Prop p = list.get(index);
		double[] w = c.pose().toWorld(p.x(), p.y() + Math.min(p.height(), 1.0) / 2, p.z());
		double reach = CaravanCampProps.REACH + 1.5;
		if (sp.getEyePos().squaredDistanceTo(w[0], w[1], w[2]) > reach * reach || sp.hasVehicle() && p.role() != CaravanCampProps.Role.STORE) {
			return;
		}
		propUses++;
		switch (p.role()) {
			case BED -> onCot(world, c, sp, p);
			case SEAT -> sitOn(world, c, sp, CaravanCampProps.FIRST_SEAT + p.seat(), w);
			case STORE -> {
				world.playSound(null, w[0], w[1], w[2], SoundEvents.BLOCK_BARREL_OPEN, SoundCategory.BLOCKS, 0.6f, 1.0f);
				CaravanTrunk.open(c, sp);
			}
			case WATER -> {
				ItemStack hand = sp.getMainHandStack();
				if (hand.isOf(Items.BUCKET)) {
					sp.setStackInHand(Hand.MAIN_HAND, ItemUsage.exchangeStack(hand, sp, new ItemStack(Items.WATER_BUCKET)));
					world.playSound(null, w[0], w[1], w[2], SoundEvents.ITEM_BUCKET_FILL, SoundCategory.BLOCKS, 0.8f, 1.0f);
					sp.sendMessage(msg("seau", "Vous remplissez votre seau au tonneau d'eau.").copy().formatted(Formatting.GOLD), true);
				} else {
					world.playSound(null, w[0], w[1], w[2], SoundEvents.ENTITY_GENERIC_DRINK, SoundCategory.PLAYERS, 0.6f, 1.05f);
					sp.sendMessage(msg("gorgee", "Une gorgée d'eau fraîche.").copy().formatted(Formatting.GOLD), true);
				}
			}
			case ALE -> {
				boolean rum = p.kind() == CaravanCampProps.Kind.RUM_BARRELS;
				world.playSound(null, w[0], w[1], w[2], SoundEvents.ENTITY_GENERIC_DRINK, SoundCategory.PLAYERS, 0.7f, 0.9f);
				sp.sendMessage((rum ? msg("rhum", "Une rasade de rhum ! Ça réchauffe.") : msg("biere", "Une bonne chope de bière, tirée au tonneau."))
						.copy().formatted(Formatting.GOLD), true);
				c.situationEvent(CaravanChatter.Situation.CAMP_BARREL);
			}
			case MEAL -> {
				boolean spit = p.kind() == CaravanCampProps.Kind.SPIT, cauldron = p.kind() == CaravanCampProps.Kind.CAULDRON;
				world.playSound(null, w[0], w[1], w[2], spit ? SoundEvents.BLOCK_CAMPFIRE_CRACKLE : SoundEvents.BLOCK_BUBBLE_COLUMN_UPWARDS_AMBIENT,
						SoundCategory.BLOCKS, 0.7f, 1.0f);
				sp.sendMessage((spit ? msg("broche", "La broche tourne, la viande dore.")
						: cauldron ? msg("chaudron", "Le chaudron bouillonne d'étranges couleurs.") : msg("marmite", "Ça mijote… et ça sent bon !"))
						.copy().formatted(Formatting.GOLD), true);
				c.situationEvent(CaravanChatter.Situation.CAMP_MEAL);
			}
			default -> {
			}
		}
	}

	/** The cot: at night (in the normal world) its sleeper lies on it, the night skipped as in a bed; by day he sits on it. */
	private void onCot(ServerWorld world, CaravanEntity c, ServerPlayerEntity sp, CaravanCampProps.Prop cot) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		boolean night = world.isNight() || world.isThundering();
		if (!night || !cs.campSleep) {
			double[] w = c.pose().toWorld(cot.x(), cot.height(), cot.z());
			sitOn(world, c, sp, CaravanCampProps.ON_COT, w);
			return;
		}
		if (!CaravanManager.mayBoard(c, sp)) {
			sp.sendMessage(msg("lit_refus", "Ce lit de camp n'est pas le vôtre.").copy().formatted(Formatting.RED), true);
			return;
		}
		if (world.getRegistryKey() != World.OVERWORLD) {
			sp.sendMessage(msg("sommeil_ailleurs", "On ne dort à la belle étoile que dans le monde normal.").copy().formatted(Formatting.YELLOW), true);
			return;
		}
		Box around = new Box(c.getX() - 8, c.getY() - 5, c.getZ() - 8, c.getX() + 8, c.getY() + 5, c.getZ() + 8);
		if (!world.getEntitiesByClass(HostileEntity.class, around, m -> m.isAngryAt(world, sp)).isEmpty()) {
			sp.sendMessage(Text.translatable("block.minecraft.bed.not_safe"), true);
			return;
		}
		if (cotSleeper != null && world.getServer().getPlayerManager().getPlayer(cotSleeper) instanceof ServerPlayerEntity q && q.isSleeping()) {
			sp.sendMessage(msg("lit_pris", "Le lit de camp est déjà pris.").copy().formatted(Formatting.YELLOW), true);
			return;
		}
		cotSleeper = sp.getUuid();
		sp.sleep(cotBlock(c, state));
		world.updateSleepingPlayers();
		slept++;
		cotSlept++;
		world.playSound(null, sp.getX(), sp.getY(), sp.getZ(), SoundEvents.BLOCK_WOOL_PLACE, SoundCategory.PLAYERS, 0.6f, 0.9f);
		sp.sendMessage(msg("lit", "Vous vous allongez sur le lit de camp. Bonne nuit !").copy().formatted(Formatting.GOLD), true);
		c.situationEvent(CaravanChatter.Situation.CAMP_BED);
	}

	/** He sits on a place of the camp (a free seat of the caravan taken for it): {@code place} the cot or a seat. */
	private void sitOn(ServerWorld world, CaravanEntity c, ServerPlayerEntity sp, int place, double[] w) {
		if (sp.hasVehicle()) {
			return;
		}
		if (!CaravanManager.mayBoard(c, sp)) {
			sp.sendMessage(Text.literal("Vous n'êtes pas autorisé à monter dans la caravane de " + c.ownerName() + ".").formatted(Formatting.RED), true);
			return;
		}
		for (int k = 1; k <= 4; k++) {
			if (CaravanCampProps.place(places, k) == place && c.seatTaken(k)) {
				sp.sendMessage(msg("place_prise", "Cette place est prise.").copy().formatted(Formatting.YELLOW), true);
				return;
			}
		}
		int seat = c.campSeat149();
		if (seat < 0) {
			sp.sendMessage(msg("places", "Il n'y a plus de place libre au camp.").copy().formatted(Formatting.YELLOW), true);
			return;
		}
		places = CaravanCampProps.withPlace(places, seat, place);
		sync(c);
		if (!c.board(sp, seat)) {
			places = CaravanCampProps.withPlace(places, seat, 0);
			sync(c);
			return;
		}
		CaravanManager.mounted(c, sp, seat);
		campSeated++;
		world.playSound(null, w[0], w[1], w[2], place == CaravanCampProps.ON_COT ? SoundEvents.BLOCK_WOOL_PLACE : SoundEvents.BLOCK_WOOD_PLACE,
				SoundCategory.PLAYERS, 0.5f, 1.0f);
		sp.sendMessage((place == CaravanCampProps.ON_COT ? msg("assis_lit", "Vous vous asseyez sur le lit de camp.") : msg("assis_camp", "Vous vous asseyez."))
				.copy().formatted(Formatting.GOLD), true);
		if (lastCooking > 0) {
			c.situationEvent(CaravanChatter.Situation.CAMP_MEAL); // food on the fire, someone sits down
		}
	}

	/** Where the cot's sleeper gets up: beside it, outwards; null when that position is not the cot's. */
	@Nullable
	private Vec3d cotWakeSpot(CaravanEntity c, Entity who, BlockPos pos) {
		CaravanCamp.State s = state(c);
		if (!s.bed() || !pos.equals(cotBlock(c, s))) {
			return null;
		}
		List<CaravanCampProps.Prop> list = props(c);
		CaravanCampProps.Prop cot = CaravanCampProps.find(list, CaravanCampProps.Kind.COT);
		if (cot == null) {
			return null;
		}
		double side = s.side() * Math.cos(Math.toRadians(cot.yaw())) >= 0 ? 1 : -1;
		// from its middle (the game's standing spot is 0.85 or 1.3 away), outwards across it first, then its other side, its
		// ends; each spot found checked against the body and the furniture
		double[] w = c.pose().toWorld(cot.x(), 0, cot.z());
		for (double turn : new double[] {-90 * side, 90 * side, 0, 180}) {
			Vec3d spot = Seats.standingSpot(c.getEntityWorld(), who, w[0], c.getY() + 1.6, w[2], (float) (c.getYaw() + cot.yaw() + turn), c.getY());
			if (spot != null && clearOfCamp(c, list, spot, who)) {
				return spot;
			}
		}
		return null;
	}

	/** Gametest: the counters of the furniture {pieces clicked, seated, laid on the cot, meals at the hay, drinks at the trough, lights set, lights taken back}. */
	public static int[] testFurnitureCounters() {
		return new int[] {propUses, campSeated, cotSlept, hayMeals, troughDrinks, lampsLit, lampsOut};
	}

	/** Gametest: the place of each passenger's seat (1..4) at the camp, packed ({@link CaravanCampProps#place}). */
	public int testPlaces() {
		return places;
	}

	/** Gametest: a click on a piece as the payload brings it. */
	public static void testUse(ServerPlayerEntity sp, CaravanEntity c, int prop) {
		use(sp, c.getId(), prop);
	}

	// ------------------------------------------------------------------ the gametest

	/** Gametest: the fire's block now (server), null when none. */
	@Nullable
	public BlockPos testFire() {
		return fire;
	}

	/** Gametest: the horse's stage on its way (server): {@link #HITCHED} .. {@link #BACKING}. */
	public int testStage() {
		return stage;
	}

	/** Gametest: the unhitched horse in the body's frame (server) {x, ground, z, yaw, activity}, null in the shafts. */
	@Nullable
	public double[] testHorse() {
		return out ? new double[] {hx, hy, hz, hyaw, activity} : null;
	}

	/** Gametest: the last fold's reason ("banc", "sifflet", "loin", "depart", "reglage", "commande"). */
	public String testLastFold() {
		return lastFold;
	}

	/** Gametest: the counters {pitched, folded, fires lit, fires put out, fires cleaned (a crash's), players laid down, foods kept}. */
	public static int[] testCounters() {
		return new int[] {pitched, folded, firesLit, firesOut, cleaned, slept, foodsKept};
	}

	/** Gametest: the fires saved in all (held or not). */
	public static int testSavedFires(MinecraftServer server) {
		return fires(server).size();
	}

	/** Gametest: a fire left as by a crash at {@code pos} (set, saved, held by nobody): the cleanup's to take back. */
	public static boolean testOrphan(ServerWorld world, BlockPos pos) {
		if (!world.getBlockState(pos).isAir()) {
			return false;
		}
		world.setBlockState(pos, Blocks.CAMPFIRE.getDefaultState(), FLAGS);
		String dim = world.getRegistryKey().getValue().toString();
		CaravanLanternLight.Ledger l = fires(world.getServer());
		l.placed(dim, cell(pos), 1);
		l.orphaned(dim, cell(pos));
		return true;
	}
}
