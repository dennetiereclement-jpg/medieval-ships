package fr.medievalships.test;

import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.BatailleApi;
import fr.medievalships.bataille.AmmoEntity;
import fr.medievalships.bataille.SiegeCarrying;
import fr.medievalships.bataille.SiegeEngines;
import fr.medievalships.client.NecroEffects;
import fr.medievalships.client.SiegeClient;
import fr.medievalships.client.render.NecroRenderer;
import fr.medievalships.client.render.SiegeAmmoRender;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeEngine;
import fr.medievalships.core.SiegeStock;
import fr.medievalships.core.TentType;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.network.SiegeInteractPayload;
import fr.medievalships.tent.TentBlock;

/**
 * In-game checks of the interactive siege engines (1.41.0), on their own stone platform south-west of the battlefield's
 * boards ({@link #X}, {@link #Z}), in adventure mode: a trebuchet, the ballista, a pile of stone balls. The player takes a
 * stone ball from the pile with a real right click (the client's ray pick, the payload, the server's checks), walks slower,
 * cannot sprint, attack nor use an item, sees it in his arms (first and third person); the trebuchet fired by a real right
 * click, unloaded, the action bar message when fired empty; reloaded with the carried ball (the arms' winch animation),
 * loaded again; the ballista taken in hand (Shift + right click), turned towards the look within its range (the yaw synced,
 * drawn turned, its sounds, the impact point turned), let go with Esc and from too far; the combat mode: a zombie at the
 * trebuchet's impact hurt, a villager and the player beside it untouched, the ballista's bolt through a villager into the
 * zombie behind; nothing hurt in decorative mode; a limited stock emptied (its bones hidden when the model has them);
 * an ammunition laid on the ground and picked up again (a second taker gets nothing), laid down at death; a battle event
 * linked, played and reset; {@code /bataille etat}. Called from {@link BatailleGameTest} (solo and dedicated server), and
 * across the solo restart ({@link #beforeRestart}, {@link #afterRestart}).
 */
public final class SiegeGameTest {
	private static final int X = 17200, Z = -140;
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final BlockPos TREB = new BlockPos(X, Y, Z), BAL = new BlockPos(X + 30, Y, Z), PILE = new BlockPos(X + 12, Y, Z - 6);
	private static final BlockPos RESTART_ENGINE = new BlockPos(X + 50, Y, Z - 20), RESTART_STOCK = new BlockPos(X + 56, Y, Z - 20);
	private static final String EVENT = "test_siege", RESTART_EVENT = "test_redemarrage";

	/** Callbacks counted (registered once per JVM). */
	private static final long[] FIRED = new long[1], IMPACTS = new long[1], RELOADS = new long[1], TAKEN = new long[1], DROPPED = new long[1];
	private static boolean listening;

	private SiegeGameTest() {
	}

	private static String pos(BlockPos p) {
		return JungleGameTest.pos(p);
	}

	private static void look(TestServerContext server, double ex, double ey, double ez, double tx, double ty, double tz) {
		JungleGameTest.look(server, ex, ey, ez, tx, ty, tz);
	}

	private static Object[] command(TestServerContext server, String command) {
		return server.computeOnServer(srv -> {
			try {
				return new Object[] {srv.getCommandManager().getDispatcher().execute(command, srv.getCommandSource()), ""};
			} catch (CommandSyntaxException e) {
				return new Object[] {-1, e.getRawMessage().getString()};
			} catch (Exception e) {
				return new Object[] {-1, String.valueOf(e)};
			}
		});
	}

	/** The engine at an anchor on the server: {state key or "", yaw, pilot uuid or "", type id}. */
	private static Object[] engine(TestServerContext server, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			if (!(w.getBlockEntity(a) instanceof NecroBlockEntity be)) {
				return new Object[] {"", 0f, "", ""};
			}
			return new Object[] {be.engine() == null ? "" : be.engine().state.key(), be.engineYaw(), be.pilot() == null ? "" : be.pilot(),
					be.tentType() == null ? "" : be.tentType().id()};
		});
	}

	/** The same on the client: {state key or "", yaw, pilot or ""}. */
	private static Object[] clientEngine(ClientGameTestContext context, BlockPos a) {
		return context.computeOnClient((MinecraftClient c) -> c.world != null && c.world.getBlockEntity(a) instanceof NecroBlockEntity be
				? new Object[] {be.engine() == null ? "" : be.engine().state.key(), be.engineYaw(), be.pilot() == null ? "" : be.pilot()}
				: new Object[] {"", 0f, ""});
	}

	private static String carried(TestServerContext server) {
		return server.computeOnServer(srv -> {
			SiegeEngine.Ammo a = SiegeCarrying.ammo(JungleGameTest.player(srv));
			return a == null ? "" : a.key();
		});
	}

	private static String clientCarried(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			SiegeEngine.Ammo a = c.player == null ? null : SiegeCarrying.ammo(c.player);
			return a == null ? "" : a.key();
		});
	}

	private static String told(TestServerContext server) {
		return server.computeOnServer(srv -> SiegeEngines.LAST_TOLD.getOrDefault(JungleGameTest.player(srv).getUuid(), ""));
	}

	/** A siege click as the client sends it, handled by the server (the player's position and look as they are). */
	private static void click(TestServerContext server, BlockPos anchor, int action, int zone, Vec3d hit) {
		server.runOnServer(srv -> SiegeEngines.handle(new SiegeInteractPayload(anchor, action, zone, (float) hit.x, (float) hit.y, (float) hit.z),
				JungleGameTest.player(srv)));
	}

	/** Waits until the engine is in a state (at most {@code max} ticks); its state then. */
	private static String waitState(ClientGameTestContext context, TestServerContext server, BlockPos a, String state, int max) {
		for (int t = 0; t < max; t += 5) {
			if (state.equals(engine(server, a)[0])) {
				return state;
			}
			context.waitTicks(5);
		}
		return String.valueOf(engine(server, a)[0]);
	}

	private static double health(TestServerContext server, String tag) {
		return server.computeOnServer(srv -> {
			double found = -2.0; // gone (killed and removed)
			for (Entity e : srv.getOverworld().getOtherEntities(null, new Box(X - 20, GROUND - 4, Z - 30, X + 70, GROUND + 20, Z + 40),
					e -> e.getCommandTags().contains(tag))) {
				if (e instanceof LivingEntity l && l.isAlive()) {
					return (double) l.getHealth(); // the living one (a killed one lies dying for a second)
				}
				found = -1.0; // dying
			}
			return found;
		});
	}

	private static void listen() {
		if (listening) {
			return;
		}
		listening = true;
		BatailleApi.TIR.register((w, p, s, k) -> FIRED[0]++);
		BatailleApi.IMPACT.register((w, p, pt, s, hit) -> IMPACTS[0]++);
		BatailleApi.RECHARGEMENT.register((w, p, s, done) -> {
			if (done) {
				RELOADS[0]++;
			}
		});
		BatailleApi.MUNITION_PRISE.register((w, p, a, st) -> TAKEN[0]++);
		BatailleApi.MUNITION_DEPOSEE.register((w, p, e, why) -> DROPPED[0]++);
	}

	// ------------------------------------------------------------------ the scenario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		TentType treb = BatailleTypes.get("trebuchet"), bal = BatailleTypes.get("baliste"), pile = BatailleTypes.get("tas_boulets");
		if (!BatailleTypes.available(treb) || !BatailleTypes.available(bal) || !BatailleTypes.available(pile)) {
			log.accept("siege: the trebuchet, the ballista or the pile of stone balls has no model in this build: the siege not exercised in game");
			return;
		}
		listen();
		String combatBefore = server.computeOnServer(srv -> ConfigManager.server().bataille.siegeCombat);
		server.runCommand("ride @p dismount");
		server.runCommand("effect clear @a");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 16, Z - 30, X + 70, Z + 30));
		context.waitTicks(20);
		JungleGameTest.platform(context, server, X - 12, Z - 26, X + 66, Z + 26);
		server.runCommand(String.format(Locale.ROOT, "kill @e[type=!minecraft:player,x=%d,y=%d,z=%d,distance=..60]", X + 25, Y, Z));
		server.runCommand("bataille munition @p aucune");
		server.runCommand(String.format(Locale.ROOT, "bataille place %s %s south", treb.id(), pos(TREB)));
		server.runCommand(String.format(Locale.ROOT, "bataille place %s %s south", bal.id(), pos(BAL)));
		server.runCommand(String.format(Locale.ROOT, "bataille place %s %s south", pile.id(), pos(PILE)));
		look(server, TREB.getX() + 15.5, Y + 8, TREB.getZ() + 16.5, TREB.getX() + 15.5, Y + 1, TREB.getZ());
		context.waitTicks(30);
		world.waitForChunksRender();
		Object[] t0 = engine(server, TREB), b0 = engine(server, BAL), ct0 = clientEngine(context, TREB);
		check.accept("charge".equals(t0[0]) && "charge".equals(b0[0]) && "charge".equals(ct0[0]),
				"siege: new engines are loaded on the server (trebuchet " + t0[0] + ", ballista " + b0[0] + ") and the client (" + ct0[0] + ")");
		boolean tension = server.computeOnServer(srv -> srv.getOverworld().getBlockEntity(BAL) instanceof NecroBlockEntity be
				&& (BatailleTypes.clip(bal, "tension") == null || "tension".equals(be.animation())));
		check.accept(tension, "siege: the loaded ballista holds the last pose of its tension");

		// ---- adventure: a real right click on the pile takes a stone ball (the client's pick, the payload, the server)
		server.runCommand("gamemode adventure @a");
		server.runCommand("item replace entity @p weapon.mainhand with minecraft:air");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		look(server, PILE.getX() + 0.5, Y + 1.62, PILE.getZ() + 3.2, PILE.getX() + 0.5, Y + 0.5, PILE.getZ() + 0.5);
		context.waitTicks(10);
		Object[] picked = context.computeOnClient((MinecraftClient c) -> {
			SiegeClient.Target t = SiegeClient.current();
			return new Object[] {t != null && t.anchor().equals(PILE), t == null ? -9 : t.zone()};
		});
		check.accept(Boolean.TRUE.equals(picked[0]), "siege: the client's ray pick finds the pile of stone balls under the crosshair (zone " + picked[1] + ")");
		long taken0 = TAKEN[0];
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(6);
		check.accept("boulet".equals(carried(server)) && "boulet".equals(clientCarried(context)) && TAKEN[0] > taken0,
				"siege: a real right click (adventure) puts a stone ball in the arms, on the server (" + carried(server) + ") and synced to the client ("
						+ clientCarried(context) + "), callback " + (TAKEN[0] - taken0));
		// slower, no sprint, no attack, no item used
		Object[] speed = server.computeOnServer(srv -> {
			ServerPlayerEntity p = JungleGameTest.player(srv);
			var inst = p.getAttributeInstance(EntityAttributes.MOVEMENT_SPEED);
			return new Object[] {inst.getValue(), inst.getBaseValue(), inst.getModifier(SiegeCarrying.SLOW) != null};
		});
		check.accept(Boolean.TRUE.equals(speed[2]) && (Double) speed[0] < (Double) speed[1] * 0.8,
				String.format(Locale.ROOT, "siege: carrying, the player walks 25 %% slower (speed %.4f of %.4f)", (Double) speed[0], (Double) speed[1]));
		context.getInput().holdKey(o -> o.forwardKey);
		context.getInput().holdKey(o -> o.sprintKey);
		context.waitTicks(8);
		boolean sprinting = context.computeOnClient((MinecraftClient c) -> c.player != null && c.player.isSprinting());
		context.getInput().releaseKey(o -> o.sprintKey);
		context.getInput().releaseKey(o -> o.forwardKey);
		boolean serverSprint = server.computeOnServer(srv -> {
			ServerPlayerEntity p = JungleGameTest.player(srv);
			p.setSprinting(true);
			return p.isSprinting();
		});
		context.waitTicks(2);
		boolean stillSprint = server.computeOnServer(srv -> JungleGameTest.player(srv).isSprinting());
		check.accept(!sprinting && serverSprint && !stillSprint, "siege: carrying, no sprint (client " + sprinting + ", server stopped: " + !stillSprint + ")");
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:zombie %d %d %d {NoAI:1b,PersistenceRequired:1b,Silent:1b,Tags:[\"siege_coup\"]}",
				PILE.getX() + 3, Y, PILE.getZ() + 3));
		context.waitTicks(2);
		Object[] attack = server.computeOnServer(srv -> {
			ServerPlayerEntity p = JungleGameTest.player(srv);
			List<Entity> z = srv.getOverworld().getOtherEntities(null, new Box(PILE).expand(8), e -> e.getCommandTags().contains("siege_coup"));
			if (z.isEmpty()) {
				return new Object[] {false, 0f, 0f};
			}
			LivingEntity zombie = (LivingEntity) z.get(0);
			float before = zombie.getHealth();
			p.attack(zombie); // what Better Combat calls
			float after = zombie.getHealth();
			ItemStack ball = new ItemStack(Items.SNOWBALL);
			p.setStackInHand(Hand.MAIN_HAND, ball);
			ActionResult used = p.interactionManager.interactItem(p, srv.getOverworld(), ball, Hand.MAIN_HAND);
			int left = p.getMainHandStack().getCount();
			p.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			zombie.discard();
			return new Object[] {true, before, after, used.isAccepted(), left};
		});
		check.accept(Boolean.TRUE.equals(attack[0]) && attack[1].equals(attack[2]), "siege: carrying, PlayerEntity#attack (Better Combat's path) hurts nothing ("
				+ attack[1] + " -> " + attack[2] + ")");
		check.accept(attack.length > 3 && Boolean.FALSE.equals(attack[3]) && Integer.valueOf(1).equals(attack[4]),
				"siege: carrying, no item is used (a snowball kept: " + (attack.length > 4 ? attack[4] : "?") + ")");
		// seen in the arms: first person, then third person (everyone sees it), in the open east of the pile
		JungleGameTest.tp(server, PILE.getX() + 8.5, Y, PILE.getZ() + 8.5, -90f, 10f);
		context.waitTicks(5);
		long fp0 = context.computeOnClient((MinecraftClient c) -> SiegeAmmoRender.drawnFirstPerson);
		context.waitTicks(5);
		long fp = context.computeOnClient((MinecraftClient c) -> SiegeAmmoRender.drawnFirstPerson) - fp0;
		shot.accept("siege_1_boulet_premiere_personne");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_FRONT));
		long tp0 = context.computeOnClient((MinecraftClient c) -> SiegeAmmoRender.drawnArms);
		context.waitTicks(8);
		long tp = context.computeOnClient((MinecraftClient c) -> SiegeAmmoRender.drawnArms) - tp0;
		shot.accept("siege_2_boulet_dans_les_bras");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		check.accept(fp > 0 && tp > 0, "siege: the stone ball drawn in the arms, in first person (" + fp + " frames) and third person (" + tp + " frames)");

		// ---- the trebuchet fired by a real right click (the stone ball laid down first: empty arms fire)
		server.runCommand("bataille munition @p aucune");
		look(server, TREB.getX() + 0.5, Y + 1.62, TREB.getZ() + 6.5, TREB.getX() + 0.5, Y + 1.2, TREB.getZ() + 0.5);
		context.waitTicks(8);
		boolean onTreb = context.computeOnClient((MinecraftClient c) -> SiegeClient.current() != null && SiegeClient.current().anchor().equals(TREB));
		long fired0 = FIRED[0], impacts0 = IMPACTS[0];
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(4);
		Object[] firing = engine(server, TREB), cfiring = clientEngine(context, TREB);
		check.accept(onTreb && "tir".equals(firing[0]) && "tir".equals(cfiring[0]) && FIRED[0] > fired0, "siege: a real right click on the trebuchet fires it"
				+ " (picked " + onTreb + ", server " + firing[0] + ", client " + cfiring[0] + ")");
		String after = waitState(context, server, TREB, "decharge", 120);
		context.waitTicks(3);
		Object[] cafter = clientEngine(context, TREB);
		boolean hidden = context.computeOnClient((MinecraftClient c) -> c.world.getBlockEntity(TREB) instanceof NecroBlockEntity be
				&& NecroRenderer.siegeHidden(be).contains(SiegeEngine.TREBUCHET.ammoBone()));
		check.accept("decharge".equals(after) && "decharge".equals(cafter[0]) && hidden && IMPACTS[0] > impacts0,
				"siege: after the shot the trebuchet is unloaded (server " + after + ", client " + cafter[0] + "), its ammunition hidden (" + hidden
						+ "), the impact called back (" + (IMPACTS[0] - impacts0) + ")");
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(4);
		check.accept(SiegeEngine.NEEDS_RELOAD.equals(told(server)) && "decharge".equals(engine(server, TREB)[0]),
				"siege: fired empty, the action bar says « " + told(server) + " » and nothing happens");

		// ---- reload with a stone ball carried: the arms empty, the winch's arm animation, loaded again
		server.runCommand("bataille munition @p boulet");
		context.waitTicks(3);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(4);
		Object[] reloading = engine(server, TREB);
		boolean operating = context.computeOnClient((MinecraftClient c) -> c.player != null && SiegeCarrying.operating(c.player, c.world.getTime()));
		check.accept("rechargement".equals(reloading[0]) && "".equals(carried(server)) && operating, "siege: a right click with the stone ball reloads"
				+ " the trebuchet (" + reloading[0] + "), the ball leaves the arms, the player turns the winch (" + operating + ")");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(20);
		shot.accept("siege_3_rechargement");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		long reloads0 = RELOADS[0];
		String loaded = waitState(context, server, TREB, "charge", 260);
		check.accept("charge".equals(loaded) && RELOADS[0] > reloads0, "siege: the reload over, the trebuchet is loaded again (" + loaded + ")");

		// ---- control: the ballista taken with Shift + right click, turned to the look within ±60°, let go
		Vec3d balHit = new Vec3d(BAL.getX() + 0.5, Y + 1.0, BAL.getZ() + 0.5);
		JungleGameTest.tp(server, BAL.getX() + 0.5, Y, BAL.getZ() - 2.5, 0f, 10f);
		context.waitTicks(5);
		click(server, BAL, SiegeInteractPayload.SNEAK_USE, -1, balHit);
		context.waitTicks(3);
		String me = server.computeOnServer(srv -> JungleGameTest.player(srv).getUuidAsString());
		Object[] ctl = engine(server, BAL), cctl = clientEngine(context, BAL);
		check.accept(me.equals(ctl[2]) && me.equals(cctl[2]), "siege: Shift + right click takes the ballista in hand (pilot on the server and the client)");
		long turned0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.siegeTurnedFrames);
		long turnSounds0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.siegeTurnSounds);
		JungleGameTest.tp(server, BAL.getX() + 0.5, Y, BAL.getZ() - 2.5, 40f, 10f);
		context.waitTicks(12);
		float mid = (Float) engine(server, BAL)[1];
		context.waitTicks(25);
		float at40 = (Float) engine(server, BAL)[1];
		JungleGameTest.tp(server, BAL.getX() + 0.5, Y, BAL.getZ() - 2.5, 130f, 10f);
		context.waitTicks(45);
		float clamped = (Float) engine(server, BAL)[1];
		float client = (Float) clientEngine(context, BAL)[1];
		long turned = context.computeOnClient((MinecraftClient c) -> NecroRenderer.siegeTurnedFrames) - turned0;
		long turnSounds = context.computeOnClient((MinecraftClient c) -> NecroEffects.siegeTurnSounds) - turnSounds0;
		check.accept(mid > 1f && mid < 39f && Math.abs(at40 - 40f) < 0.5f, String.format(Locale.ROOT,
				"siege: the ballista turns progressively towards the look (%.1f° after 0.6 s, %.1f° then, target 40°)", mid, at40));
		check.accept(Math.abs(clamped - 60f) < 0.5f && Math.abs(client - clamped) < 1f, String.format(Locale.ROOT,
				"siege: within its range (looking 130°: %.1f°, the client %.1f°)", clamped, client));
		check.accept(turned > 0 && turnSounds > 0, "siege: drawn turned (" + turned + " frames) with the sounds of its turning (" + turnSounds + ")");
		Object[] point = server.computeOnServer(srv -> {
			NecroBlockEntity be = SiegeEngines.at(srv.getOverworld(), BAL);
			if (be == null) {
				return new Object[] {0.0, 0.0};
			}
			Vec3d p = SiegeEngines.impactPoint(be, SiegeEngines.spec(bal));
			return new Object[] {p.x - (BAL.getX() + 0.5), p.z - (BAL.getZ() + 0.5)};
		});
		check.accept((Double) point[0] < -5 && (Double) point[1] > 3, String.format(Locale.ROOT,
				"siege: the impact point turned with it (%.1f, %.1f from the anchor: towards the west)", (Double) point[0], (Double) point[1]));
		shot.accept("siege_4_baliste_tournee");
		// a screen opened lets go (Esc's game menu would pause the solo game: the inventory, which does not, is the same path)
		context.setScreen(() -> new net.minecraft.client.gui.screen.ingame.InventoryScreen(MinecraftClient.getInstance().player));
		context.waitTicks(6);
		context.setScreen(() -> null);
		check.accept("".equals(engine(server, BAL)[2]), "siege: a screen opened (Esc, the inventory) lets go of the ballista (pilot \""
				+ engine(server, BAL)[2] + "\")");
		// taken again; too far: let go; taken again; Shift + right click: let go
		click(server, BAL, SiegeInteractPayload.SNEAK_USE, -1, balHit);
		context.waitTicks(2);
		boolean again = me.equals(engine(server, BAL)[2]);
		JungleGameTest.tp(server, BAL.getX() + 0.5, Y, BAL.getZ() - 14.5, 0f, 10f);
		context.waitTicks(5);
		boolean farGone = "".equals(engine(server, BAL)[2]);
		JungleGameTest.tp(server, BAL.getX() + 0.5, Y, BAL.getZ() - 2.5, 0f, 10f);
		context.waitTicks(5);
		click(server, BAL, SiegeInteractPayload.SNEAK_USE, -1, balHit);
		context.waitTicks(2);
		click(server, BAL, SiegeInteractPayload.SNEAK_USE, -1, balHit);
		context.waitTicks(2);
		check.accept(again && farGone && "".equals(engine(server, BAL)[2]), "siege: let go when too far (" + farGone + ") and with Shift + right click");

		// ---- combat mode, at night (no zombie burns): the trebuchet's impact, the ballista's bolt; PvE only
		server.runCommand("time set 18000");
		server.runOnServer(srv -> {
			ConfigManager.server().bataille.siegeCombat = "combat";
			NecroBlockEntity be = SiegeEngines.at(srv.getOverworld(), BAL);
			if (be != null && be.engine() != null) {
				be.engine().yaw = 0f;
				be.siegeChanged(srv.getOverworld());
			}
		});
		Vec3d impact = server.computeOnServer(srv -> SiegeEngines.impactPoint(SiegeEngines.at(srv.getOverworld(), TREB), SiegeEngines.spec(treb)));
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:zombie %.2f %d %.2f {NoAI:1b,PersistenceRequired:1b,Silent:1b,Tags:[\"siege_zombie\"]}",
				impact.x, Y, impact.z));
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:villager %.2f %d %.2f {NoAI:1b,PersistenceRequired:1b,Silent:1b,Tags:[\"siege_villageois\"]}",
				impact.x + 1.5, Y, impact.z));
		JungleGameTest.tp(server, impact.x - 1.5, Y, impact.z, 180f, 0f);
		context.waitTicks(5);
		double z0 = health(server, "siege_zombie"), v0 = health(server, "siege_villageois");
		float p0 = server.computeOnServer(srv -> JungleGameTest.player(srv).getHealth());
		long hurt0 = server.computeOnServer(srv -> SiegeEngines.hurt);
		Object[] fire = command(server, "bataille engin " + pos(TREB) + " tirer");
		waitState(context, server, TREB, "decharge", 120);
		double z1 = health(server, "siege_zombie"), v1 = health(server, "siege_villageois");
		float p1 = server.computeOnServer(srv -> JungleGameTest.player(srv).getHealth());
		check.accept(Integer.valueOf(1).equals(fire[0]) && (z1 < z0 || z1 < -0.5), String.format(Locale.ROOT,
				"siege: combat mode, the trebuchet's impact hurts the zombie there (%.1f -> %.1f)", z0, z1));
		check.accept(v1 == v0 && p1 == p0, String.format(Locale.ROOT, "siege: the villager (%.1f -> %.1f) and the player (%.1f -> %.1f) beside it untouched",
				v0, v1, p0, p1));
		// the ballista: a villager in front, the zombie behind it on the bolt's path
		server.runCommand("kill @e[tag=siege_zombie]");
		server.runCommand("kill @e[tag=siege_villageois]");
		JungleGameTest.tp(server, BAL.getX() - 4.5, Y, BAL.getZ() - 3.5, 0f, 10f);
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:villager %d.5 %d %d.5 {NoAI:1b,PersistenceRequired:1b,Silent:1b,Tags:[\"siege_villageois\"]}",
				BAL.getX(), Y, BAL.getZ() + 5));
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:zombie %d.5 %d %d.5 {NoAI:1b,PersistenceRequired:1b,Silent:1b,Tags:[\"siege_zombie\"]}",
				BAL.getX(), Y, BAL.getZ() + 9));
		context.waitTicks(5);
		double bz0 = health(server, "siege_zombie"), bv0 = health(server, "siege_villageois");
		command(server, "bataille engin " + pos(BAL) + " tirer");
		waitState(context, server, BAL, "decharge", 60);
		double bz1 = health(server, "siege_zombie"), bv1 = health(server, "siege_villageois");
		check.accept((bz1 < bz0 || bz1 < -0.5) && bv1 == bv0, String.format(Locale.ROOT,
				"siege: the ballista's bolt passes the villager (%.1f -> %.1f) and hurts the zombie behind it (%.1f -> %.1f)", bv0, bv1, bz0, bz1));
		long hurt = server.computeOnServer(srv -> SiegeEngines.hurt) - hurt0;
		log.accept("siege: combat mode hurt " + hurt + " target(s)");
		// decorative: nothing hurt
		server.runOnServer(srv -> ConfigManager.server().bataille.siegeCombat = "decoratif");
		command(server, "bataille engin " + pos(BAL) + " recharger");
		waitState(context, server, BAL, "charge", 160);
		server.runCommand("kill @e[tag=siege_zombie]");
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:zombie %d.5 %d %d.5 {NoAI:1b,PersistenceRequired:1b,Silent:1b,Tags:[\"siege_zombie\"]}",
				BAL.getX(), Y, BAL.getZ() + 9));
		context.waitTicks(3);
		double dz0 = health(server, "siege_zombie");
		command(server, "bataille engin " + pos(BAL) + " tirer");
		waitState(context, server, BAL, "decharge", 60);
		double dz1 = health(server, "siege_zombie");
		check.accept(dz0 > 0 && dz1 == dz0, String.format(Locale.ROOT, "siege: decorative mode (the default), the bolt hurts nobody (%.1f -> %.1f)", dz0, dz1));
		server.runCommand("kill @e[tag=siege_zombie]");
		server.runCommand("kill @e[tag=siege_villageois]");
		server.runCommand("time set 6000");
		command(server, "bataille engin " + pos(TREB) + " recharger");
		command(server, "bataille engin " + pos(BAL) + " recharger");

		// ---- a limited stock: emptied (its bones hidden when its model has them), then empty
		Object[] lim = command(server, "bataille stock " + pos(PILE) + " limite 2");
		look(server, PILE.getX() + 0.5, Y + 1.62, PILE.getZ() + 3.2, PILE.getX() + 0.5, Y + 0.5, PILE.getZ() + 0.5);
		context.waitTicks(6);
		Vec3d pileHit = new Vec3d(PILE.getX() + 0.5, Y + 0.5, PILE.getZ() + 0.5);
		click(server, PILE, SiegeInteractPayload.USE, 0, pileHit);
		context.waitTicks(3);
		boolean first = "boulet".equals(carried(server));
		List<SiegeStock.Zone> zones = BatailleTypes.stocks(pile);
		boolean bones = !zones.isEmpty() && !zones.get(0).bones().isEmpty();
		boolean boneHidden = context.computeOnClient((MinecraftClient c) -> c.world.getBlockEntity(PILE) instanceof NecroBlockEntity be
				&& (!bones || NecroRenderer.siegeHidden(be).contains(zones.get(0).bones().get(0))));
		server.runCommand("bataille munition @p aucune");
		click(server, PILE, SiegeInteractPayload.USE, 0, pileHit);
		context.waitTicks(3);
		boolean second = "boulet".equals(carried(server));
		server.runCommand("bataille munition @p aucune");
		click(server, PILE, SiegeInteractPayload.USE, 0, pileHit);
		context.waitTicks(3);
		boolean third = "boulet".equals(carried(server));
		check.accept(Integer.valueOf(1).equals(lim[0]) && first && second && !third && "Ce stock est vide.".equals(told(server)),
				"siege: a limited stock of 2 gives 2 stone balls, then « " + told(server) + " »");
		check.accept(boneHidden, bones ? "siege: the limited stock's first bone hidden once one is taken" : "siege: the pile's model has no stock bones yet"
				+ " (the bones hidden are checked by JUnit)");
		command(server, "bataille stock " + pos(PILE) + " illimite");

		// ---- laid on the ground (Shift + right click), picked up with a right click; a second taker gets nothing
		server.runCommand("bataille munition @p boulet");
		Vec3d groundAt = new Vec3d(PILE.getX() + 0.5, Y, PILE.getZ() + 3.5);
		look(server, PILE.getX() + 0.5, Y + 1.62, PILE.getZ() + 6.0, groundAt.x, Y + 0.3, groundAt.z);
		context.waitTicks(4);
		long dropped0 = DROPPED[0];
		click(server, BlockPos.ofFloored(groundAt), SiegeInteractPayload.DROP, -1, groundAt);
		context.waitTicks(10);
		Object[] ground = server.computeOnServer(srv -> {
			List<? extends AmmoEntity> list = srv.getOverworld().getEntitiesByType(net.minecraft.util.TypeFilter.instanceOf(AmmoEntity.class), e -> !e.isRemoved());
			return new Object[] {list.size(), list.isEmpty() ? "" : String.valueOf(list.get(0).ammo())};
		});
		long gd0 = context.computeOnClient((MinecraftClient c) -> SiegeAmmoRender.drawnGround);
		context.waitTicks(6);
		long gd = context.computeOnClient((MinecraftClient c) -> SiegeAmmoRender.drawnGround) - gd0;
		check.accept(Integer.valueOf(1).equals(ground[0]) && "".equals(carried(server)) && DROPPED[0] > dropped0 && gd > 0,
				"siege: Shift + right click on the ground lays the stone ball down (" + ground[0] + " on the ground, " + ground[1] + ", drawn " + gd
						+ " frames)");
		shot.accept("siege_5_boulet_au_sol");
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(6);
		int pickedUp = server.computeOnServer(srv -> srv.getOverworld().getEntitiesByType(net.minecraft.util.TypeFilter.instanceOf(AmmoEntity.class),
				e -> !e.isRemoved()).size());
		check.accept("boulet".equals(carried(server)) && pickedUp == 0,
				"siege: a right click on it picks it up again (carried " + carried(server) + ", left on the ground " + pickedUp + ")");
		// anti-duplication: laid down, taken by the player, then a second player tries in the same tick
		Object[] dupe = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			ServerPlayerEntity p = JungleGameTest.player(srv);
			if (!SiegeCarrying.carrying(p)) {
				SiegeEngines.give(p, SiegeEngine.Ammo.BOULET);
			}
			AmmoEntity e = SiegeCarrying.drop(p, groundAt, "test");
			if (e == null) {
				return new Object[] {false, true, true, -1L, false};
			}
			ActionResult a = e.interact(p, Hand.MAIN_HAND);
			ServerPlayerEntity other = net.fabricmc.fabric.api.entity.FakePlayer.get(w);
			ActionResult b = e.interact(other, Hand.MAIN_HAND);
			boolean otherCarries = SiegeCarrying.carrying(other);
			long left = w.getEntitiesByType(net.minecraft.util.TypeFilter.instanceOf(AmmoEntity.class), x -> !x.isRemoved()).size();
			return new Object[] {a.isAccepted(), b.isAccepted(), otherCarries, left, SiegeCarrying.carrying(p)};
		});
		check.accept(Boolean.TRUE.equals(dupe[0]) && Boolean.FALSE.equals(dupe[1]) && Boolean.FALSE.equals(dupe[2]) && Long.valueOf(0).equals(dupe[3])
				&& Boolean.TRUE.equals(dupe[4]), "siege: picked up once only: a second taker in the same tick gets nothing (" + dupe[1] + ", " + dupe[2]
						+ "), nothing left on the ground (" + dupe[3] + ")");
		// death: laid on the ground where the player was (the death event as the server fires it)
		Object[] death = server.computeOnServer(srv -> {
			ServerPlayerEntity p = JungleGameTest.player(srv);
			Vec3d at = new Vec3d(p.getX(), p.getY(), p.getZ());
			net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents.AFTER_DEATH.invoker().afterDeath(p, srv.getOverworld().getDamageSources().generic());
			List<? extends AmmoEntity> list = srv.getOverworld().getEntitiesByType(net.minecraft.util.TypeFilter.instanceOf(AmmoEntity.class), e -> !e.isRemoved());
			double d = list.isEmpty() ? 99 : Math.sqrt(list.get(0).squaredDistanceTo(at));
			list.forEach(Entity::discard);
			return new Object[] {SiegeCarrying.carrying(p), list.size(), d};
		});
		check.accept(Boolean.FALSE.equals(death[0]) && Integer.valueOf(1).equals(death[1]) && (Double) death[2] < 1.5,
				String.format(Locale.ROOT, "siege: at death the ammunition is laid where the player was (%s on the ground, %.2f blocks away)", death[1],
						(Double) death[2]));

		// ---- a battle event: linked (the trebuchet loaded, the pile limited), played, reset
		waitState(context, server, TREB, "charge", 260);
		command(server, "bataille stock " + pos(PILE) + " limite 3");
		Object[] l1 = command(server, "bataille evenement lier " + EVENT + " " + pos(TREB));
		Object[] l2 = command(server, "bataille evenement lier " + EVENT + " " + pos(PILE));
		command(server, "bataille engin " + pos(TREB) + " tirer");
		click(server, PILE, SiegeInteractPayload.USE, 0, pileHit);
		context.waitTicks(3);
		boolean playing = "boulet".equals(carried(server));
		waitState(context, server, TREB, "decharge", 120);
		Object[] list = command(server, "bataille evenement liste");
		Object[] reset = command(server, "bataille evenement reinitialiser " + EVENT);
		context.waitTicks(3);
		Object[] tr = engine(server, TREB);
		int pileCount = server.computeOnServer(srv -> {
			NecroBlockEntity be = SiegeEngines.at(srv.getOverworld(), PILE);
			return be == null || be.stocks() == null || be.stocks().isEmpty() ? -1 : be.stocks().get(0).count;
		});
		check.accept(Integer.valueOf(1).equals(l1[0]) && Integer.valueOf(1).equals(l2[0]) && playing && ((Integer) list[0]) >= 1,
				"siege: /bataille evenement lier (the trebuchet, the pile), liste (" + list[0] + ")");
		check.accept(Integer.valueOf(2).equals(reset[0]) && "charge".equals(tr[0]) && pileCount == 3 && "".equals(carried(server)),
				"siege: /bataille evenement reinitialiser: the trebuchet loaded again (" + tr[0] + "), the pile full again (" + pileCount
						+ "), the ball taken from it out of the arms (" + carried(server) + ")");
		// the states: the trebuchet damaged in place and back, the event's state, the ballista without its damaged model yet
		Object[] dmg = command(server, "bataille etat " + pos(TREB) + " endommage");
		Object[] td = engine(server, TREB);
		TentType damaged = BatailleTypes.get("trebuchet_endommage");
		boolean swapped = BatailleTypes.available(damaged) ? damaged.id().equals(td[3]) : "endommage".equals(td[0]);
		boolean facing = server.computeOnServer(srv -> srv.getOverworld().getBlockState(TREB).getBlock() instanceof TentBlock
				&& TentBlock.quarter(srv.getOverworld().getBlockState(TREB)) == 0);
		Object[] back = command(server, "bataille etat " + pos(TREB) + " charge");
		Object[] tb = engine(server, TREB);
		check.accept(Integer.valueOf(1).equals(dmg[0]) && swapped && facing && Integer.valueOf(1).equals(back[0]) && treb.id().equals(tb[3])
				&& "charge".equals(tb[0]), "siege: /bataille etat endommage puts the damaged trebuchet in place (" + td[3] + ", facing kept " + facing
						+ "), charge brings the operational one back (" + tb[3] + ", " + tb[0] + ")");
		command(server, "bataille evenement etat " + EVENT + " construction");
		Object[] tc = engine(server, TREB);
		command(server, "bataille evenement reinitialiser " + EVENT);
		Object[] tr2 = engine(server, TREB);
		check.accept(!treb.id().equals(tc[3]) || "construction".equals(tc[0]), "siege: /bataille evenement etat construction (" + tc[3] + ")");
		check.accept(treb.id().equals(tr2[3]) && "charge".equals(tr2[0]), "siege: the event reset brings the operational trebuchet back (" + tr2[3] + ")");
		command(server, "bataille etat " + pos(BAL) + " endommage");
		Object[] bd = engine(server, BAL);
		TentType balDamaged = BatailleTypes.get("baliste_endommagee");
		boolean balOk = BatailleTypes.available(balDamaged) ? balDamaged.id().equals(bd[3]) : "endommage".equals(bd[0]) && bal.id().equals(bd[3]);
		Object[] refuse = command(server, "bataille engin " + pos(BAL) + " tirer");
		check.accept(balOk && Integer.valueOf(-1).equals(refuse[0]), "siege: the ballista damaged (" + bd[3] + ", " + bd[0] + ") never fires (\"" + refuse[1]
				+ "\")");
		command(server, "bataille etat " + pos(BAL) + " charge");
		command(server, "bataille evenement delier " + pos(TREB));
		command(server, "bataille evenement delier " + pos(PILE));

		// ---- clean up
		server.runCommand("bataille munition @p aucune");
		server.runOnServer(srv -> ConfigManager.server().bataille.siegeCombat = combatBefore);
		for (BlockPos p : new BlockPos[] {TREB, BAL, PILE}) {
			server.runCommand("bataille remove " + pos(p));
		}
		server.runCommand(String.format(Locale.ROOT, "kill @e[type=!minecraft:player,x=%d,y=%d,z=%d,distance=..60]", X + 25, Y, Z));
		context.waitTicks(5);
		server.runCommand("gamemode spectator @a");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 30, X + 70, Z + 30));
	}

	// ------------------------------------------------------------------ across the restart (solo)

	private static boolean restartReady;

	/** Before the restart: a trebuchet unloaded and turned 17°, a limited pile at 2, both linked to an event. */
	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		TentType treb = BatailleTypes.get("trebuchet"), pile = BatailleTypes.get("tas_boulets");
		restartReady = BatailleTypes.available(treb) && BatailleTypes.available(pile);
		if (!restartReady) {
			return;
		}
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART_ENGINE.getX() - 8, RESTART_ENGINE.getZ() - 8,
				RESTART_STOCK.getX() + 8, RESTART_STOCK.getZ() + 8));
		context.waitTicks(10);
		JungleGameTest.platform(context, server, RESTART_ENGINE.getX() - 6, RESTART_ENGINE.getZ() - 6, RESTART_STOCK.getX() + 6, RESTART_STOCK.getZ() + 16);
		server.runCommand(String.format(Locale.ROOT, "bataille place %s %s south", treb.id(), pos(RESTART_ENGINE)));
		server.runCommand(String.format(Locale.ROOT, "bataille place %s %s south", pile.id(), pos(RESTART_STOCK)));
		context.waitTicks(5);
		command(server, "bataille etat " + pos(RESTART_ENGINE) + " decharge");
		server.runOnServer(srv -> {
			NecroBlockEntity be = SiegeEngines.at(srv.getOverworld(), RESTART_ENGINE);
			if (be != null && be.engine() != null) {
				be.engine().yaw = 17f;
				be.siegeChanged(srv.getOverworld());
			}
		});
		command(server, "bataille stock " + pos(RESTART_STOCK) + " limite 2");
		command(server, "bataille evenement lier " + RESTART_EVENT + " " + pos(RESTART_ENGINE));
		command(server, "bataille evenement lier " + RESTART_EVENT + " " + pos(RESTART_STOCK));
		context.waitTicks(3);
		Object[] e = engine(server, RESTART_ENGINE);
		check.accept("decharge".equals(e[0]) && Math.abs((Float) e[1] - 17f) < 0.01f, "siege: before the restart, a trebuchet unloaded and turned 17° ("
				+ e[0] + ", " + e[1] + "), a limited pile, both linked to an event");
	}

	/** After the restart: the engine's state and yaw, the stock's count and the event kept; then reset and removed. */
	public static void afterRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		if (!restartReady) {
			return;
		}
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART_ENGINE.getX() - 8, RESTART_ENGINE.getZ() - 8,
				RESTART_STOCK.getX() + 8, RESTART_STOCK.getZ() + 8));
		JungleGameTest.look(server, RESTART_ENGINE.getX() + 3, Y + 6, RESTART_ENGINE.getZ() + 12, RESTART_ENGINE.getX() + 3, Y + 1, RESTART_ENGINE.getZ());
		context.waitTicks(30);
		Object[] e = engine(server, RESTART_ENGINE), ce = clientEngine(context, RESTART_ENGINE);
		Object[] stock = server.computeOnServer(srv -> {
			NecroBlockEntity be = SiegeEngines.at(srv.getOverworld(), RESTART_STOCK);
			SiegeStock.Counter c = be == null || be.stocks() == null || be.stocks().isEmpty() ? null : be.stocks().get(0);
			return new Object[] {c == null ? "" : c.mode.key(), c == null ? -1 : c.count};
		});
		List<String> linked = server.computeOnServer(srv -> BatailleApi.objetsLies(srv, RESTART_EVENT));
		check.accept("decharge".equals(e[0]) && Math.abs((Float) e[1] - 17f) < 0.01f && "decharge".equals(ce[0]), "siege: after the restart the trebuchet is"
				+ " still unloaded and turned (" + e[0] + ", " + e[1] + "°; client " + ce[0] + ")");
		check.accept("limite".equals(stock[0]) && Integer.valueOf(2).equals(stock[1]) && linked.size() == 2,
				"siege: after the restart the pile is still limited at " + stock[1] + " (" + stock[0] + ") and the event keeps its " + linked.size()
						+ " objects");
		Object[] reset = command(server, "bataille evenement reinitialiser " + RESTART_EVENT);
		Object[] r = engine(server, RESTART_ENGINE);
		check.accept(Integer.valueOf(2).equals(reset[0]) && "decharge".equals(r[0]), "siege: the event reset after the restart puts back the state of the"
				+ " link (" + r[0] + ")");
		command(server, "bataille evenement delier " + pos(RESTART_ENGINE));
		command(server, "bataille evenement delier " + pos(RESTART_STOCK));
		server.runCommand("bataille remove " + pos(RESTART_ENGINE));
		server.runCommand("bataille remove " + pos(RESTART_STOCK));
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART_ENGINE.getX() - 8, RESTART_ENGINE.getZ() - 8,
				RESTART_STOCK.getX() + 8, RESTART_STOCK.getZ() + 8));
	}
}
