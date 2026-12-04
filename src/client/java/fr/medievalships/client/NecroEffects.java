package fr.medievalships.client;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.DustColorTransitionParticleEffect;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleType;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.particle.SimpleParticleType;
import net.minecraft.particle.TintedParticleEffect;
import net.minecraft.registry.Registries;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.World;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.render.NecroRenderer;
import fr.medievalships.client.render.NecroRig;
import fr.medievalships.client.render.TentModels;
import fr.medievalships.core.BatailleSettings;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.JungleTypes;
import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.NecroSettings;
import fr.medievalships.core.NecroTypes;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.core.TentType;
import fr.medievalships.necro.NecroBlockEntity;

/**
 * The necromantic decorations' effects on the client (1.36.0; 1.37.0: the jungle decorations' too), from their block
 * entity's client ticker, discreet and cheap: only for a decoration within {@code effectsDistance} blocks of the player (24
 * by default; the {@code necro} settings for a necromantic decoration, the {@code jungle} ones for a jungle decoration),
 * nothing on the server. Particles at the {@code fx_*} points of the model, in the variant's colours (necrotic violet and
 * black, blood red with its drops, unholy green with its green smoke, spectral turquoise with its souls) or, for the jungle,
 * in natural colours (turquoise runes, ordinary flames, water drops, green leaves): {@code fx_rise} motes that rise,
 * {@code fx_smoke} smoke or energy, {@code fx_drip} drops that fall, {@code fx_spore} spores, {@code fx_soul} soul fragments;
 * 1.37.0: {@code fx_mist} creeping mist, {@code fx_bubble} bubbles that rise and burst, {@code fx_flame} a small flame of the
 * variant's colour (blood red, unholy green, necrotic violet, spectral soul fire; an ordinary flame in the jungle),
 * {@code fx_leaf} a falling leaf, {@code fx_insect} small insects or fireflies, {@code fx_glint} a spark; at most
 * {@link NecroAnimation#MAX_PARTICLES_PER_SECOND} a second per decoration, 40 % of that with the particles set to
 * "decreased", none set to "minimal" or with the {@code particles} setting off. Ambient sounds far apart (25 to 75 s) and
 * quiet (the "ambient" volume), chosen per decoration among vanilla sounds — whispers, a low hum, bones cracking, a
 * heartbeat-like pulse, a spectral chime (1.36.0); wood creaking, magic crackling, a spectral breath (1.37.0); in the
 * jungle, creaking ropes and wood, lapping water and insects, nothing loud (most jungle decorations are silent) — off with
 * the {@code sounds} setting. Without the model's points (a model not there yet) one point of the decoration's usual kind at
 * two thirds of its height.
 *
 * <p>1.39.0, the battlefield decorations ({@link #batailleTick}, their {@code bataille} settings): natural colours, their own
 * points {@code fx_ember} (embers and sparks rising from a fire), {@code fx_blacksmoke} (the burning wreckage's thick black
 * smoke), {@code fx_steam} (light steam over the campfire's pot) and {@code fx_cartsmoke} (a burnt cart's light smoke, only
 * with the setting {@code cartSmoke}, off by default), the same budget per decoration times {@code particleChance}; near a
 * decoration with flames or embers (the campfire, the burning wreckage, the abandoned camp, any model with {@code fx_ember}
 * or {@code fx_flame} points or flickering flames) the soft crackle of a campfire now and then (every 8 to 20 s, quiet). The
 * flames are only drawn: nothing burns, no fire is lit.
 *
 * <p>1.40.0, the siege: the {@code fx_spark} points (a field forge's sparks flying from the hearth), and the events of the
 * siege engines' triggered animations ({@link #siegeEvents}, the descriptor's {@code "anims"}): at their time, once per
 * cycle of a looping one, for a player within the animation distance with {@code siegeAnimations} on — wood creaking, the
 * mechanism's release (a dispenser, a piston), the ballista's string (a crossbow), the projectile's whoosh, the impact (a
 * soft explosion that breaks nothing and a stone blow, with the ground's dust at the named {@code fx_impact_<n>} point), dust
 * alone, wooden wheels rolling, a chain; the sounds with {@code siegeSounds}, the dust with the particles. Nothing is hurt,
 * broken or spawned: they are only sounds and particles.
 */
public final class NecroEffects {
	/** Particles and sounds played so far by these effects on this client (the in-game test reads them). */
	public static long spawned, sounds;
	/** The same for the jungle decorations alone (1.37.0). */
	public static long jungleSpawned, jungleSounds;
	/** The same for the battlefield decorations alone (1.39.0); {@link #batailleCrackles}: the fire crackles among their sounds. */
	public static long batailleSpawned, batailleSounds, batailleCrackles;
	/**
	 * 1.40.0: the siege engines' animation events played so far on this client (sounds and dust), the sounds among them, the
	 * dust particles they made, and the events by type ("impact" -> 2...).
	 */
	public static long siegeEvents, siegeEventSounds, siegeEventDust;
	public static final Map<String, Long> SIEGE_EVENTS = new java.util.concurrent.ConcurrentHashMap<>();
	/** A triggered animation the client learns of within this many seconds of its start plays its first events. */
	public static final double FRESH_SECONDS = 1.5;
	/** The interval between two crackles of a battlefield fire (ticks: 8 to 20 s), rare and soft. */
	public static final int CRACKLE_MIN_TICKS = 160, CRACKLE_MAX_TICKS = 400;
	/** Particles emitted so far per kind of point (index: {@link NecroRig.Fx#ordinal()}). */
	public static final long[] BY_KIND = new long[NecroRig.Fx.values().length];
	/** The sounds played so far, as "decoration key: sound id" (the in-game test logs them). */
	public static final Set<String> PLAYED = new TreeSet<>();
	/**
	 * Tests only: when set, a decoration's next ambient sound comes within a few seconds instead of 25 to 75 s (the
	 * in-game test checks that the sounds play and which ones). Off in play.
	 */
	public static volatile boolean promptSounds;

	/** The usual kind of a decoration's points, used when its model has none. */
	private static final Map<String, NecroRig.Fx> USUAL = Map.ofEntries(Map.entry("cristaux_flottants", NecroRig.Fx.RISE),
			Map.entry("obelisque", NecroRig.Fx.RISE), Map.entry("puits", NecroRig.Fx.RISE), Map.entry("fissure", NecroRig.Fx.SMOKE),
			Map.entry("sarcophage", NecroRig.Fx.SMOKE), Map.entry("crane_dragon", NecroRig.Fx.SMOKE), Map.entry("racines", NecroRig.Fx.DRIP),
			Map.entry("arbre_mort", NecroRig.Fx.DRIP), Map.entry("statue", NecroRig.Fx.DRIP), Map.entry("champignons", NecroRig.Fx.SPORE),
			// 1.37.0, necromantic
			Map.entry("petit_mausolee", NecroRig.Fx.MIST), Map.entry("table_necromantique", NecroRig.Fx.BUBBLE),
			Map.entry("groupement_bougies", NecroRig.Fx.FLAME), Map.entry("tombes_niche", NecroRig.Fx.FLAME),
			Map.entry("autel_sacrificiel", NecroRig.Fx.RISE), Map.entry("sarcophage_entrouvert", NecroRig.Fx.SMOKE),
			Map.entry("stele_necromancienne", NecroRig.Fx.GLINT), Map.entry("ensemble_steles", NecroRig.Fx.GLINT),
			Map.entry("cercle_rituel", NecroRig.Fx.RISE), Map.entry("statue_gardien", NecroRig.Fx.RISE),
			Map.entry("ensemble_tombes", NecroRig.Fx.SMOKE), Map.entry("groupement_tombes", NecroRig.Fx.SMOKE),
			Map.entry("tombe_effondree", NecroRig.Fx.SMOKE));
	/** The usual kind of a jungle decoration's points when its model has none (null: no particle at all). */
	private static final Map<String, NecroRig.Fx> USUAL_JUNGLE = Map.ofEntries(Map.entry("paniers_tresses", NecroRig.Fx.INSECT),
			Map.entry("lanternes_suspendues", NecroRig.Fx.FLAME), Map.entry("autel_sacrificiel", NecroRig.Fx.FLAME),
			Map.entry("disque_ancien", NecroRig.Fx.GLINT), Map.entry("bassin_ancien", NecroRig.Fx.DRIP), Map.entry("statue_moussue", NecroRig.Fx.LEAF),
			Map.entry("arche_naturelle", NecroRig.Fx.LEAF), Map.entry("arche_ruinee", NecroRig.Fx.LEAF), Map.entry("colonne_brisee", NecroRig.Fx.LEAF),
			Map.entry("statue_serpent", NecroRig.Fx.LEAF), Map.entry("totem_casse", NecroRig.Fx.LEAF));
	/** The usual kind of a battlefield decoration's points when its model has none (null: no particle at all). */
	private static final Map<String, NecroRig.Fx> USUAL_BATAILLE = Map.of("feu_camp", NecroRig.Fx.SMOKE, "epave_feu", NecroRig.Fx.BLACKSMOKE);
	/**
	 * The share of a battlefield decoration's particle budget a kind of point uses (1.39.0): the fire's smoke and embers in
	 * full, the steam and a burnt cart's smoke lighter.
	 */
	private static final Map<NecroRig.Fx, Double> WEIGHT_BATAILLE = Map.of(NecroRig.Fx.STEAM, 0.6, NecroRig.Fx.CARTSMOKE, 0.5, NecroRig.Fx.LEAF, 0.45,
			NecroRig.Fx.GLINT, 0.5, NecroRig.Fx.INSECT, 0.7, NecroRig.Fx.MIST, 0.7, NecroRig.Fx.SPARK, 0.8);
	/** The share of the decoration's particle budget a kind of point uses (a falling leaf or a spark now and then). */
	private static final Map<NecroRig.Fx, Double> WEIGHT = Map.of(NecroRig.Fx.LEAF, 0.45, NecroRig.Fx.GLINT, 0.6, NecroRig.Fx.INSECT, 0.8,
			NecroRig.Fx.BUBBLE, 0.6, NecroRig.Fx.MIST, 0.8);

	private NecroEffects() {
	}

	/** Hands the decorations' client ticker to these effects. */
	public static void install() {
		NecroBlockEntity.clientEffects = NecroEffects::tick;
	}

	private static void tick(NecroBlockEntity be) {
		MinecraftClient mc = MinecraftClient.getInstance();
		World world = be.getWorld();
		if (world == null || mc.player == null || mc.world != world) {
			return;
		}
		TentType type = be.tentType();
		if (type == null) {
			return;
		}
		boolean jungle = type.isJungle();
		NecroSettings s = NecroRenderer.settings(type);
		if (s instanceof BatailleSettings bs && type.isBataille()) {
			// 1.40.0: a siege engine's triggered animation, its events (their own settings)
			siegeEvents(be, mc, world, type, bs);
			// 1.41.0: an engine turning under its pilot creaks and rolls
			turnSounds(be, mc, world, bs);
		}
		if (!s.particles && !s.sounds) {
			return;
		}
		if (type.isBataille()) {
			// 1.39.0: the battlefield decorations have their own effects
			BatailleTypes.Name bn = BatailleTypes.nameOf(type);
			// 1.41.0: the war tents, their effects keyed by their type ("tente_forge", "tente_cuisine"...)
			fr.medievalships.core.TenteTypes.Look tl = bn == null ? fr.medievalships.core.TenteTypes.lookOf(type) : null;
			String bkey = bn != null ? bn.key() : tl != null ? "tente_" + tl.kind().key() : null;
			if (bkey != null && s instanceof BatailleSettings bs) {
				batailleTick(be, mc, world, type, bkey, bs);
			}
			return;
		}
		NecroTypes.Variant v = jungle ? null : NecroTypes.variantOf(type);
		String key;
		if (jungle) {
			JungleTypes.Name jn = JungleTypes.nameOf(type);
			key = jn == null ? null : jn.key();
		} else {
			NecroTypes.Name n = NecroTypes.nameOf(type);
			key = n == null || v == null ? null : n.key();
		}
		if (key == null) {
			return;
		}
		BlockPos pos = be.getPos();
		double cx = pos.getX() + 0.5, cy = pos.getY(), cz = pos.getZ() + 0.5;
		double far = s.effectsDistance;
		if (mc.player.squaredDistanceTo(cx, cy + 1.0, cz) > far * far) {
			return;
		}
		int q = be.quarter();
		Random r = world.random;
		if (s.particles) {
			BbModel model = TentModels.get(type);
			List<NecroRig.Point> points = model == null ? List.of() : NecroRig.of(model).points;
			// the points of the other variants' bones (only_<variant>_*) stay silent
			NecroTypes.Variant look = NecroTypes.look(type);
			int count = 0;
			for (NecroRig.Point p : points) {
				count += p.emitsFor(look) ? 1 : 0;
			}
			int mode = mc.options.getParticles().getValue().ordinal();
			if (count == 0) {
				// no point of its own (a model without any, or not there yet): one of its usual kind, two thirds up
				NecroRig.Fx usual = jungle ? USUAL_JUNGLE.get(key) : USUAL.getOrDefault(key, NecroRig.Fx.SOUL);
				if (usual != null && r.nextDouble() < NecroAnimation.chancePerTick(1, mode, WEIGHT.getOrDefault(usual, 1.0))) {
					emit(world, usual, v, cx, cy + Math.max(0.2, type.extent().height() * 0.66), cz, r, jungle);
				}
			} else {
				double chance = NecroAnimation.chancePerTick(count, mode, 1.0);
				for (NecroRig.Point p : points) {
					if (chance > 0 && p.emitsFor(look) && r.nextDouble() < chance * WEIGHT.getOrDefault(p.kind(), 1.0)) {
						double[] w = TentType.rotate(p.x(), p.z(), q);
						emit(world, p.kind(), v, cx + w[0], cy + p.y(), cz + w[1], r, jungle);
					}
				}
			}
		}
		if (s.sounds) {
			long now = world.getTime();
			if (be.nextSound == 0 || now < be.nextSound - 4 * NecroAnimation.SOUND_MAX_TICKS) {
				// the first one comes at a random moment, so that the decorations of a place never sound together
				be.nextSound = now + (long) (r.nextDouble() * NecroAnimation.SOUND_MAX_TICKS);
			} else if (now >= be.nextSound) {
				if (jungle) {
					jungleAmbient(world, key, cx, cy + type.extent().height() * 0.5, cz, r);
				} else {
					ambient(world, key, v, cx, cy + type.extent().height() * 0.5, cz, r);
				}
				be.nextSound = now + NecroAnimation.soundInterval(r.nextDouble());
			}
			if (promptSounds && be.nextSound - now > 80) {
				be.nextSound = now + 10 + r.nextInt(60);
			}
		}
	}

	/** A particle of a kind in a variant's colours (null: the jungle's natural ones), around a world point. */
	private static void emit(World world, NecroRig.Fx kind, NecroTypes.Variant v, double x, double y, double z, Random r, boolean jungle) {
		x += (r.nextDouble() - 0.5) * 0.2;
		z += (r.nextDouble() - 0.5) * 0.2;
		BY_KIND[kind.ordinal()]++;
		if (jungle || v == null) {
			long before = spawned;
			jungleEmit(world, kind, x, y, z, r);
			jungleSpawned += spawned - before;
			return;
		}
		ParticleEffect main = new DustParticleEffect(v.primary(), 0.9f);
		ParticleEffect fading = new DustColorTransitionParticleEffect(v.primary(), v.secondary(), 1.3f);
		switch (kind) {
			case RISE -> {
				// motes that rise: the variant's colour, now and then its own (a reverse portal mote, a soul flame)
				ParticleEffect own = switch (v) {
					case NECROTIQUE -> ParticleTypes.REVERSE_PORTAL;
					case SPECTRAL -> ParticleTypes.SOUL_FIRE_FLAME;
					default -> main;
				};
				boolean special = r.nextInt(3) == 0;
				add(world, special ? own : main, x, y, z, 0, special ? 0.03 : 0.8, 0);
			}
			case SMOKE -> {
				// smoke or energy: a puff fading from the variant's colour to its dark one (violet to black, green to dark green)
				ParticleEffect smoke = new DustColorTransitionParticleEffect(v.primary(), v.secondary(), v == NecroTypes.Variant.IMPIE ? 2.2f : 1.7f);
				add(world, smoke, x, y, z, (r.nextDouble() - 0.5) * 0.2, 0.25, (r.nextDouble() - 0.5) * 0.2);
				if (v == NecroTypes.Variant.SPECTRAL && r.nextInt(3) == 0) {
					add(world, ParticleTypes.SOUL_FIRE_FLAME, x, y, z, 0, 0.015, 0);
				} else if (v == NecroTypes.Variant.NECROTIQUE && r.nextInt(4) == 0) {
					add(world, ParticleTypes.SMOKE, x, y, z, 0, 0.02, 0);
				}
			}
			case DRIP -> {
				// drops that fall: an obsidian tear (violet), blood, poison, spectral water
				ParticleEffect drop = switch (v) {
					case NECROTIQUE -> ParticleTypes.FALLING_OBSIDIAN_TEAR;
					case SANG -> new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.REDSTONE_BLOCK.getDefaultState());
					case IMPIE -> ParticleTypes.FALLING_SPORE_BLOSSOM;
					case SPECTRAL -> new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.WARPED_WART_BLOCK.getDefaultState());
				};
				add(world, drop, x, y, z, 0, 0, 0);
			}
			case SPORE -> {
				// spores drifting about
				ParticleEffect spore = switch (v) {
					case SANG -> ParticleTypes.CRIMSON_SPORE;
					case SPECTRAL -> ParticleTypes.WARPED_SPORE;
					case IMPIE -> ParticleTypes.SPORE_BLOSSOM_AIR;
					case NECROTIQUE -> new DustParticleEffect(v.primary(), 0.6f);
				};
				add(world, spore, x + (r.nextDouble() - 0.5) * 0.6, y + r.nextDouble() * 0.3, z + (r.nextDouble() - 0.5) * 0.6, (r.nextDouble() - 0.5) * 0.02,
						0.01, (r.nextDouble() - 0.5) * 0.02);
			}
			case SOUL -> {
				// soul fragments: a spectral soul, or a fading mote of the variant's colour rising slowly
				if (v == NecroTypes.Variant.SPECTRAL && r.nextInt(2) == 0) {
					add(world, r.nextInt(3) == 0 ? ParticleTypes.SCULK_SOUL : ParticleTypes.SOUL, x, y, z, 0, 0.02, 0);
				} else if (v == NecroTypes.Variant.NECROTIQUE && r.nextInt(3) == 0) {
					add(world, ParticleTypes.REVERSE_PORTAL, x, y, z, 0, 0.02, 0);
				} else {
					add(world, fading, x, y, z, 0, 0.4, 0);
				}
			}
			case MIST -> {
				// creeping mist (the mausoleum's grate): a big slow puff of the variant's colours, drifting out along the ground
				double a = r.nextDouble() * Math.PI * 2;
				ParticleEffect mist = new DustColorTransitionParticleEffect(v == NecroTypes.Variant.SPECTRAL ? v.secondary() : v.primary(),
						v == NecroTypes.Variant.SPECTRAL ? v.primary() : v.secondary(), 2.6f + r.nextFloat() * 0.8f);
				add(world, mist, x, y, z, Math.cos(a) * 0.35, -0.05, Math.sin(a) * 0.35);
				if (v == NecroTypes.Variant.SPECTRAL && r.nextInt(4) == 0) {
					add(world, ParticleTypes.SOUL, x, y, z, Math.cos(a) * 0.01, 0.005, Math.sin(a) * 0.01);
				}
			}
			case BUBBLE -> {
				// bubbles rising from a potion and bursting: a swirl of the potion's colour, then a pop a little higher
				add(world, TintedParticleEffect.create(ParticleTypes.ENTITY_EFFECT, 0xFF000000 | v.primary()), x, y, z, 0, 0.25, 0);
				if (r.nextInt(2) == 0) {
					add(world, ParticleTypes.BUBBLE_POP, x, y + 0.15 + r.nextDouble() * 0.15, z, 0, 0.01, 0);
				}
			}
			case FLAME -> {
				// a small flame of the variant's colour: blood red, unholy green (the copper torch's flame when the game has it),
				// necrotic violet, spectral soul fire
				ParticleEffect flame = switch (v) {
					case SPECTRAL -> ParticleTypes.SOUL_FIRE_FLAME;
					case IMPIE -> simple("copper_fire_flame", new DustColorTransitionParticleEffect(0x7CFF3A, v.primary(), 0.7f));
					case SANG -> new DustColorTransitionParticleEffect(0xFF3A1A, v.primary(), 0.7f);
					case NECROTIQUE -> new DustColorTransitionParticleEffect(0xC77BFF, v.primary(), 0.7f);
				};
				boolean dust = !(flame instanceof SimpleParticleType);
				add(world, flame, x, y, z, 0, dust ? 0.12 : 0.004, 0);
			}
			case LEAF -> {
				// a dead leaf falling
				add(world, new BlockStateParticleEffect(ParticleTypes.FALLING_DUST,
						(v == NecroTypes.Variant.SANG ? Blocks.CRIMSON_ROOTS : Blocks.DEAD_BUSH).getDefaultState()), x, y, z, 0, 0, 0);
			}
			case INSECT -> {
				// small flies darting about: dark specks, now and then a mote of the variant's colour
				add(world, r.nextInt(4) == 0 ? new DustParticleEffect(v.primary(), 0.5f) : new DustParticleEffect(0x1E1A14, 0.45f),
						x + (r.nextDouble() - 0.5) * 0.5, y + r.nextDouble() * 0.3, z + (r.nextDouble() - 0.5) * 0.5,
						(r.nextDouble() - 0.5) * 0.8, (r.nextDouble() - 0.5) * 0.4, (r.nextDouble() - 0.5) * 0.8);
			}
			case GLINT -> {
				// a spark on the runes: a still mote of the variant's colour, the spectral ones glowing
				add(world, v == NecroTypes.Variant.SPECTRAL && r.nextInt(2) == 0 ? ParticleTypes.GLOW : new DustParticleEffect(v.primary(), 0.55f),
						x, y, z, 0, 0, 0);
			}
		}
	}

	/**
	 * The effects of a battlefield decoration near the player (1.39.0): particles at its model's points (the cart smoke only
	 * with {@code cartSmoke}), at most the decorations' budget times {@code particleChance}; the soft crackle of a fire now and
	 * then near one with flames or embers. Within {@code effectsDistance} only; client side only.
	 */
	private static void batailleTick(NecroBlockEntity be, MinecraftClient mc, World world, TentType type, String key, BatailleSettings s) {
		BlockPos pos = be.getPos();
		double cx = pos.getX() + 0.5, cy = pos.getY(), cz = pos.getZ() + 0.5;
		double far = s.effectsDistance;
		if (mc.player.squaredDistanceTo(cx, cy + 1.0, cz) > far * far) {
			return;
		}
		int q = be.quarter();
		Random r = world.random;
		BbModel model = TentModels.get(type);
		NecroRig rig = model == null ? null : NecroRig.of(model);
		List<NecroRig.Point> points = rig == null ? List.of() : rig.points;
		if (s.particles && s.particleChance > 0) {
			int count = 0;
			for (NecroRig.Point p : points) {
				count += p.kind() != NecroRig.Fx.CARTSMOKE || s.cartSmoke ? 1 : 0;
			}
			int mode = mc.options.getParticles().getValue().ordinal();
			if (count == 0) {
				// no point of its own (a model without any): the fires' usual smoke, two fifths up
				NecroRig.Fx usual = points.isEmpty() ? USUAL_BATAILLE.get(key) : null;
				if (usual != null && r.nextDouble() < NecroAnimation.chancePerTick(1, mode, 1.0) * s.particleChance) {
					batailleEmit(world, usual, cx, cy + Math.max(0.2, type.extent().height() * 0.4), cz, r);
				}
			} else {
				double chance = NecroAnimation.chancePerTick(count, mode, 1.0) * s.particleChance;
				for (NecroRig.Point p : points) {
					if (p.kind() == NecroRig.Fx.CARTSMOKE && !s.cartSmoke) {
						continue; // a burnt cart's smoke: only with the setting
					}
					if (chance > 0 && r.nextDouble() < chance * WEIGHT_BATAILLE.getOrDefault(p.kind(), 1.0)) {
						double[] w = TentType.rotate(p.x(), p.z(), q);
						batailleEmit(world, p.kind(), cx + w[0], cy + p.y(), cz + w[1], r);
					}
				}
			}
		}
		if (s.sounds && (BatailleTypes.FIRES.contains(key) || burns(rig))) {
			long now = world.getTime();
			if (be.nextSound == 0 || now < be.nextSound - 4 * CRACKLE_MAX_TICKS) {
				// the first one at a random moment, so that two fires never crackle together
				be.nextSound = now + (long) (r.nextDouble() * CRACKLE_MAX_TICKS);
			} else if (now >= be.nextSound) {
				double[] at = firePoint(points, q);
				double fx = at == null ? cx : cx + at[0], fy = at == null ? cy + Math.min(1.0, type.extent().height() * 0.4) : cy + at[1];
				double fz = at == null ? cz : cz + at[2];
				play(world, "bataille_" + key, SoundEvents.BLOCK_CAMPFIRE_CRACKLE, fx, fy, fz, 0.3f + r.nextFloat() * 0.15f, 0.8f + r.nextFloat() * 0.3f,
						false);
				batailleSounds++;
				batailleCrackles++;
				if ("tente_cuisine".equals(key) && r.nextInt(2) == 0) {
					// 1.41.0: the kitchen tent's pot simmering
					play(world, "bataille_tente_cuisine_marmite", SoundEvents.BLOCK_BREWING_STAND_BREW, fx, fy + 0.3, fz, 0.25f, 0.6f + r.nextFloat() * 0.2f, false);
				}
				be.nextSound = now + CRACKLE_MIN_TICKS + r.nextInt(CRACKLE_MAX_TICKS - CRACKLE_MIN_TICKS + 1);
			}
			if (promptSounds && be.nextSound - now > 80) {
				be.nextSound = now + 10 + r.nextInt(60);
			}
		}
	}

	/** Does a battlefield model burn: embers or flame points, flickering flames? */
	private static boolean burns(NecroRig rig) {
		if (rig == null) {
			return false;
		}
		for (NecroRig.Point p : rig.points) {
			if (p.kind() == NecroRig.Fx.EMBER || p.kind() == NecroRig.Fx.FLAME || p.kind() == NecroRig.Fx.SPARK) {
				return true;
			}
		}
		for (NecroRig.Part p : rig.parts) {
			if (p.kind == NecroAnimation.Motion.FLICKER) {
				return true;
			}
		}
		return false;
	}

	/** The first ember or flame point of a model turned to the facing ({x, y, z} from the anchor's centre), or null. */
	private static double[] firePoint(List<NecroRig.Point> points, int q) {
		for (NecroRig.Point p : points) {
			if (p.kind() == NecroRig.Fx.EMBER || p.kind() == NecroRig.Fx.FLAME) {
				double[] w = TentType.rotate(p.x(), p.z(), q);
				return new double[] {w[0], p.y(), w[1]};
			}
		}
		return null;
	}

	/**
	 * A particle of the battlefield (1.39.0), natural colours: embers and sparks rising, thick black smoke, light steam, a
	 * burnt cart's smoke, small flames, the campfire's smoke, ash, dust, flies, a glint on metal. Only particles: nothing
	 * burns.
	 */
	private static void batailleEmit(World world, NecroRig.Fx kind, double x, double y, double z, Random r) {
		x += (r.nextDouble() - 0.5) * 0.2;
		z += (r.nextDouble() - 0.5) * 0.2;
		BY_KIND[kind.ordinal()]++;
		long before = spawned;
		switch (kind) {
			case EMBER -> {
				// embers and sparks rising from the fire, glowing orange and fading to dark red; now and then a small flame
				if (r.nextInt(4) == 0) {
					add(world, ParticleTypes.SMALL_FLAME, x, y, z, (r.nextDouble() - 0.5) * 0.01, 0.03 + r.nextDouble() * 0.03, (r.nextDouble() - 0.5) * 0.01);
				} else {
					add(world, new DustColorTransitionParticleEffect(0xFFB43A, 0x6A1A08, 0.35f + r.nextFloat() * 0.25f), x, y, z, (r.nextDouble() - 0.5) * 0.4,
							0.8 + r.nextDouble() * 0.8, (r.nextDouble() - 0.5) * 0.4);
				}
			}
			case BLACKSMOKE -> {
				// thick black smoke: dark puffs rising and spreading
				if (r.nextInt(3) == 0) {
					add(world, new DustColorTransitionParticleEffect(0x2A2624, 0x0E0C0B, 3.2f + r.nextFloat()), x, y, z, (r.nextDouble() - 0.5) * 0.15, 0.45,
							(r.nextDouble() - 0.5) * 0.15);
				} else {
					add(world, ParticleTypes.LARGE_SMOKE, x, y, z, (r.nextDouble() - 0.5) * 0.02, 0.05 + r.nextDouble() * 0.03, (r.nextDouble() - 0.5) * 0.02);
				}
			}
			case STEAM -> add(world, ParticleTypes.WHITE_SMOKE, x, y, z, (r.nextDouble() - 0.5) * 0.01, 0.02 + r.nextDouble() * 0.02,
					(r.nextDouble() - 0.5) * 0.01);
			case CARTSMOKE -> {
				// a burnt cart's light smoke: thin grey wisps, now and then a slow puff
				if (r.nextInt(5) == 0) {
					add(world, ParticleTypes.CAMPFIRE_COSY_SMOKE, x, y, z, 0, 0.012, 0);
				} else {
					add(world, ParticleTypes.SMOKE, x, y, z, 0, 0.02, 0);
				}
			}
			case FLAME -> add(world, r.nextInt(3) == 0 ? ParticleTypes.FLAME : ParticleTypes.SMALL_FLAME, x, y, z, 0, 0.006, 0);
			case SPARK -> {
				// 1.40.0, a forge's sparks: bright specks flung up and out of the hearth, cooling from yellow to red; now and then
				// a heavier spark that arcs down smoking
				if (r.nextInt(4) == 0) {
					add(world, ParticleTypes.LAVA, x, y, z, 0, 0, 0);
				} else {
					add(world, new DustColorTransitionParticleEffect(0xFFE38A, 0xD2400E, 0.2f + r.nextFloat() * 0.15f), x, y, z, (r.nextDouble() - 0.5) * 1.6,
							1.0 + r.nextDouble() * 1.4, (r.nextDouble() - 0.5) * 1.6);
				}
			}
			case SMOKE -> {
				// a campfire's light smoke
				if (r.nextInt(3) == 0) {
					add(world, ParticleTypes.CAMPFIRE_COSY_SMOKE, x, y, z, 0, 0.015, 0);
				} else {
					add(world, ParticleTypes.SMOKE, x, y, z, 0, 0.03, 0);
				}
			}
			case RISE, SOUL, SPORE -> add(world, new DustColorTransitionParticleEffect(0x8A8580, 0x3A3836, 0.6f), x, y, z, 0, 0.4, 0); // ash
			case MIST -> {
				double a = r.nextDouble() * Math.PI * 2;
				add(world, new DustColorTransitionParticleEffect(0xC9C2B4, 0x8E887C, 2.6f), x, y, z, Math.cos(a) * 0.3, -0.05, Math.sin(a) * 0.3);
			}
			case DRIP -> add(world, ParticleTypes.DRIPPING_WATER, x, y, z, 0, 0, 0);
			case BUBBLE -> add(world, ParticleTypes.BUBBLE_POP, x, y, z, 0, 0.01, 0);
			case LEAF -> add(world, new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.OAK_LEAVES.getDefaultState()), x, y, z, 0, 0, 0);
			case INSECT -> add(world, new DustParticleEffect(0x1E1A14, 0.4f), x + (r.nextDouble() - 0.5) * 0.6, y + r.nextDouble() * 0.35,
					z + (r.nextDouble() - 0.5) * 0.6, (r.nextDouble() - 0.5) * 0.8, (r.nextDouble() - 0.5) * 0.4, (r.nextDouble() - 0.5) * 0.8);
			case GLINT -> add(world, new DustParticleEffect(0xEDE6CF, 0.5f), x, y, z, 0, 0, 0);
		}
		batailleSpawned += spawned - before;
	}

	// ------------------------------------------------------------------ 1.40.0: the siege engines' animation events

	/**
	 * The events of a siege engine's triggered animation due since the last tick (its descriptor's {@code "anims"}), played
	 * for a player within the animation distance with {@code siegeAnimations} on; the block entity's cursor moves on in any
	 * case, so that nothing piles up far away. An animation the client learns of more than {@link #FRESH_SECONDS} after its
	 * start (a chunk loaded later, a player coming back) does not replay the events already behind it.
	 */
	private static void siegeEvents(NecroBlockEntity be, MinecraftClient mc, World world, TentType type, BatailleSettings s) {
		String anim = be.animation();
		if (anim == null) {
			be.eventAnimation = null;
			return;
		}
		double elapsed = SiegeAnimation.elapsed(world.getTime(), be.animationStart());
		if (!anim.equals(be.eventAnimation) || be.eventStart != be.animationStart()) {
			be.eventAnimation = anim;
			be.eventStart = be.animationStart();
			be.eventCursor = elapsed < FRESH_SECONDS ? -1e-3 : elapsed;
		}
		double from = be.eventCursor;
		be.eventCursor = Math.max(from, elapsed);
		SiegeAnimation.Spec spec = BatailleTypes.anims(type).get(anim);
		if (spec == null || spec.events().isEmpty() || !(elapsed > from) || !s.siegeAnimations) {
			return;
		}
		BbModel model = TentModels.get(type);
		BbModel.Animation clip = model == null ? null : model.animations.get(anim);
		if (clip == null) {
			return; // nothing drawn moves: nothing heard
		}
		BlockPos pos = be.getPos();
		double cx = pos.getX() + 0.5, cy = pos.getY(), cz = pos.getZ() + 0.5;
		double far = s.animationDistance;
		if (mc.player.squaredDistanceTo(cx, cy + 1.0, cz) > far * far) {
			return; // drawn still over there
		}
		NecroRig rig = NecroRig.of(model);
		int q = be.quarter();
		String key = BatailleTypes.nameOf(type) == null ? type.id() : "bataille_" + BatailleTypes.nameOf(type).key();
		SiegeAnimation.Loop loop = switch (clip.loop) {
			case LOOP -> SiegeAnimation.Loop.LOOP;
			case HOLD -> SiegeAnimation.Loop.HOLD;
			case ONCE -> SiegeAnimation.Loop.ONCE;
		};
		double length = clip.length > 0 ? clip.length : spec.length();
		SiegeAnimation.eventsBetween(spec, length, SiegeAnimation.cycles(loop, be.animationLoop()), from, elapsed, e -> {
			double[] at = e.point() == null ? null : rig.marks.get(e.point());
			double x = cx, y = cy + Math.min(1.5, type.extent().height() * 0.4), z = cz;
			if (at != null) {
				// 1.41.0: turned with the engine's yaw, like its model
				double[] w = fr.medievalships.core.SiegeEngine.toWorld(at[0], at[1], at[2], q, be.engineYaw());
				x = cx + w[0];
				y = cy + w[1];
				z = cz + w[2];
			}
			siegeEvent(world, mc, key + " " + anim, e.type(), x, y, z, s);
		});
	}

	/** 1.41.0: the sounds of the engines turning, played so far. */
	public static long siegeTurnSounds;

	/**
	 * 1.41.0: an engine turning (its synced yaw moving) creaks, its wheels or frame rolling on the ground, every few degrees,
	 * within the animation distance with {@code siegeSounds} on.
	 */
	private static void turnSounds(NecroBlockEntity be, MinecraftClient mc, World world, BatailleSettings s) {
		if (be.engine() == null) {
			return;
		}
		float yaw = be.engineYaw();
		if (Float.isNaN(be.soundYaw)) {
			be.soundYaw = yaw;
			return;
		}
		if (Math.abs(yaw - be.soundYaw) < 4f) {
			return;
		}
		be.soundYaw = yaw;
		BlockPos pos = be.getPos();
		double cx = pos.getX() + 0.5, cy = pos.getY() + 0.5, cz = pos.getZ() + 0.5;
		double far = s.animationDistance;
		if (!s.siegeSounds || mc.player.squaredDistanceTo(cx, cy, cz) > far * far) {
			return;
		}
		Random r = world.random;
		SoundEvent sound = r.nextBoolean() ? sound("block.grindstone.use", SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN) : SoundEvents.BLOCK_WOODEN_DOOR_OPEN;
		world.playSoundClient(cx, cy, cz, sound, SoundCategory.BLOCKS, 0.45f, 0.45f + r.nextFloat() * 0.15f, false);
		sounds++;
		batailleSounds++;
		siegeTurnSounds++;
	}

	/** One event of a siege engine's animation at a world point: its sound (with {@code siegeSounds}) and dust. */
	private static void siegeEvent(World world, MinecraftClient mc, String what, String type, double x, double y, double z, BatailleSettings s) {
		Random r = world.random;
		siegeEvents++;
		SIEGE_EVENTS.merge(type, 1L, Long::sum);
		if (s.siegeSounds) {
			float jitter = 0.92f + r.nextFloat() * 0.16f;
			switch (type) {
				case "creak" -> siegeSound(world, what, r.nextBoolean() ? SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN : SoundEvents.BLOCK_WOODEN_DOOR_OPEN, x, y, z,
						0.9f, 0.5f * jitter);
				case "release" -> {
					siegeSound(world, what, sound("block.dispenser.launch", SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN), x, y, z, 1.0f, 0.6f * jitter);
					siegeSound(world, what, sound("block.piston.contract", SoundEvents.BLOCK_WOODEN_DOOR_OPEN), x, y, z, 0.7f, 0.55f * jitter);
				}
				case "twang" -> siegeSound(world, what, sound("item.crossbow.shoot", SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN), x, y, z, 1.2f, 0.55f * jitter);
				case "whoosh" -> siegeSound(world, what, sound("item.trident.throw", sound("entity.arrow.shoot", SoundEvents.BLOCK_WOODEN_DOOR_OPEN)), x, y, z,
						1.2f, 0.5f * jitter);
				case "impact" -> {
					// a soft explosion (breaks nothing) and a stone blow, heard from the whole animation distance
					siegeSound(world, what, sound("entity.generic.explode", SoundEvents.BLOCK_WOODEN_DOOR_OPEN), x, y, z, 1.4f, 1.5f * jitter);
					siegeSound(world, what, sound("block.stone.break", SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN), x, y, z, 1.6f, 0.6f * jitter);
				}
				case "wheel" -> siegeSound(world, what, sound("block.grindstone.use", SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN), x, y, z, 0.5f, 0.5f * jitter);
				case "chain" -> siegeSound(world, what, sound("block.chain.place", sound("block.iron_door.open", SoundEvents.BLOCK_WOODEN_DOOR_OPEN)), x, y, z,
						0.9f, 0.7f * jitter);
				default -> {
					// "dust": no sound
				}
			}
		}
		if (("impact".equals(type) || "dust".equals(type)) && s.particles && s.particleChance > 0) {
			int mode = mc.options.getParticles().getValue().ordinal();
			if (mode >= 2) {
				return; // "minimal"
			}
			boolean impact = "impact".equals(type);
			int n = (int) Math.round((impact ? 24 : 12) * Math.min(1.5, s.particleChance) * (mode == 1 ? 0.4 : 1.0));
			BlockState ground = ground(world, x, y, z);
			BlockStateParticleEffect dust = new BlockStateParticleEffect(ParticleTypes.BLOCK, ground);
			long before = spawned;
			for (int k = 0; k < n; k++) {
				double a = r.nextDouble() * Math.PI * 2, d = r.nextDouble() * (impact ? 1.2 : 0.7);
				add(world, dust, x + Math.cos(a) * d, y + 0.1 + r.nextDouble() * 0.3, z + Math.sin(a) * d, Math.cos(a) * 0.15, 0.15 + r.nextDouble() * 0.25,
						Math.sin(a) * 0.15);
			}
			if (impact) {
				for (int k = 0; k < Math.max(1, n / 6); k++) {
					add(world, ParticleTypes.POOF, x + (r.nextDouble() - 0.5), y + 0.3, z + (r.nextDouble() - 0.5), 0, 0.03, 0);
				}
			}
			siegeEventDust += spawned - before;
			batailleSpawned += spawned - before;
		}
	}

	/** The ground under a point (the first solid block within 6 blocks down, not a prop's anchor), else dirt: the dust's colour. */
	private static BlockState ground(World world, double x, double y, double z) {
		BlockPos.Mutable p = new BlockPos.Mutable();
		for (int k = 0; k <= 6; k++) {
			p.set(Math.floor(x), Math.floor(y + 0.2) - k, Math.floor(z));
			BlockState st = world.getBlockState(p);
			if (!st.isAir() && !(st.getBlock() instanceof fr.medievalships.tent.TentBlock) && !st.getCollisionShape(world, p).isEmpty()) {
				return st;
			}
		}
		return Blocks.DIRT.getDefaultState();
	}

	private static void siegeSound(World world, String what, SoundEvent sound, double x, double y, double z, float volume, float pitch) {
		world.playSoundClient(x, y, z, sound, SoundCategory.BLOCKS, volume, pitch, false);
		sounds++;
		batailleSounds++;
		siegeEventSounds++;
		if (PLAYED.size() < 200) {
			PLAYED.add(what + ": " + sound.id());
		}
	}

	/** A particle of the jungle (no variant): natural colours, turquoise runes, ordinary flames, water drops, green leaves. */
	private static void jungleEmit(World world, NecroRig.Fx kind, double x, double y, double z, Random r) {
		switch (kind) {
			case RISE, SOUL -> {
				// motes of the ancient runes rising, turquoise
				add(world, new DustColorTransitionParticleEffect(JungleTypes.RUNE_COLOR, JungleTypes.RUNE_PALE, 0.8f), x, y, z, 0, 0.6, 0);
			}
			case SMOKE -> add(world, ParticleTypes.SMOKE, x, y, z, 0, 0.02, 0);
			case DRIP -> add(world, ParticleTypes.DRIPPING_WATER, x, y, z, 0, 0, 0);
			case SPORE -> add(world, ParticleTypes.SPORE_BLOSSOM_AIR, x + (r.nextDouble() - 0.5) * 0.6, y, z + (r.nextDouble() - 0.5) * 0.6, 0, 0.005, 0);
			case MIST -> {
				double a = r.nextDouble() * Math.PI * 2;
				add(world, new DustColorTransitionParticleEffect(0xDDE6DA, 0x9FB39A, 2.8f), x, y, z, Math.cos(a) * 0.3, -0.05, Math.sin(a) * 0.3);
			}
			case BUBBLE -> {
				// bubbles rising in the basin's water and bursting at its surface
				add(world, TintedParticleEffect.create(ParticleTypes.ENTITY_EFFECT, 0xFF7FD8E8), x, y, z, 0, 0.2, 0);
				if (r.nextBoolean()) {
					add(world, ParticleTypes.BUBBLE_POP, x, y + 0.1, z, 0, 0.01, 0);
				}
			}
			case FLAME -> add(world, ParticleTypes.SMALL_FLAME, x, y, z, 0, 0.004, 0);
			case LEAF -> add(world, new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.JUNGLE_LEAVES.getDefaultState()), x, y, z, 0, 0, 0);
			case INSECT -> {
				// small insects round the fruit, now and then a firefly (when the game has them)
				ParticleEffect fly = r.nextInt(3) == 0 ? simple("firefly", new DustParticleEffect(0xE8F27A, 0.5f)) : new DustParticleEffect(0x221C12, 0.4f);
				add(world, fly, x + (r.nextDouble() - 0.5) * 0.6, y + r.nextDouble() * 0.35, z + (r.nextDouble() - 0.5) * 0.6,
						(r.nextDouble() - 0.5) * 0.8, (r.nextDouble() - 0.5) * 0.4, (r.nextDouble() - 0.5) * 0.8);
			}
			case GLINT -> add(world, r.nextInt(2) == 0 ? ParticleTypes.GLOW : new DustParticleEffect(JungleTypes.RUNE_COLOR, 0.55f), x, y, z, 0, 0, 0);
		}
	}

	private static final Map<String, ParticleEffect> SIMPLE = new HashMap<>();

	/** A vanilla particle without options by its id when the game has it ({@code copper_fire_flame}, {@code firefly}), else {@code fallback}. */
	private static ParticleEffect simple(String id, ParticleEffect fallback) {
		ParticleEffect found = SIMPLE.computeIfAbsent(id, k -> {
			ParticleType<?> t = Registries.PARTICLE_TYPE.get(RegistryKey.of(RegistryKeys.PARTICLE_TYPE, Identifier.ofVanilla(k)));
			return t instanceof SimpleParticleType s ? s : ParticleTypes.SMOKE; // SMOKE: a marker for "absent"
		});
		return found == ParticleTypes.SMOKE ? fallback : found;
	}

	private static final Map<String, SoundEvent> SOUND = new HashMap<>();

	/** A vanilla sound by its id when the game has it ({@code particle.soul_escape}...), else {@code fallback}. */
	private static SoundEvent sound(String id, SoundEvent fallback) {
		SoundEvent found = SOUND.computeIfAbsent(id, k -> {
			SoundEvent e = Registries.SOUND_EVENT.get(RegistryKey.of(RegistryKeys.SOUND_EVENT, Identifier.ofVanilla(k)));
			return e == null ? fallback : e;
		});
		return found == null ? fallback : found;
	}

	private static void add(World world, ParticleEffect effect, double x, double y, double z, double vx, double vy, double vz) {
		world.addParticleClient(effect, x, y, z, vx, vy, vz);
		spawned++;
	}

	/**
	 * One quiet ambient sound of a necromantic decoration: bones cracking (the bones), a low hum (crystals, rift, sarcophagus,
	 * well), a heartbeat-like pulse (eggs, plant, mushrooms), whispers (roots, tree, statue, arch; 1.37.0: the graves, the
	 * steles, the throne), wood creaking (1.37.0: the cart, the camp, the gallows, the signpost, the crates), magic crackling
	 * (1.37.0: the ritual circle, the altar, the table, the candles, the ajar sarcophagus), a spectral breath (1.37.0: the
	 * mausoleum, the niche tombs, the monumental tomb, the guardian); a spectral chime now and then for the spectral variant,
	 * the blood variant's pulse a little deeper.
	 */
	private static void ambient(World world, String key, NecroTypes.Variant v, double x, double y, double z, Random r) {
		SoundEvent sound;
		float volume, pitch;
		if (v == NecroTypes.Variant.SPECTRAL && r.nextInt(3) == 0) {
			sound = SoundEvents.BLOCK_AMETHYST_BLOCK_CHIME;
			volume = 0.3f;
			pitch = 0.5f + r.nextFloat() * 0.15f;
		} else {
			switch (key) {
				case "oeufs", "plante", "champignons" -> {
					sound = SoundEvents.ENTITY_WARDEN_HEARTBEAT;
					volume = 0.35f;
					pitch = v == NecroTypes.Variant.SANG ? 0.7f : 0.85f + r.nextFloat() * 0.1f;
				}
				case "racines", "arbre_mort", "statue", "arche", "ensemble_tombes", "groupement_tombes", "tombe_effondree", "stele_necromancienne",
						"ensemble_steles", "trone_ruine" -> {
					sound = SoundEvents.ENTITY_VEX_AMBIENT;
					volume = 0.12f;
					pitch = 0.45f + r.nextFloat() * 0.1f;
				}
				case "cristal_geant", "amas_cristaux", "cristaux_flottants", "obelisque", "fissure", "sarcophage", "puits" -> {
					sound = SoundEvents.BLOCK_BEACON_AMBIENT;
					volume = 0.25f;
					pitch = 0.5f + r.nextFloat() * 0.1f;
				}
				case "charrette_brisee", "camp_abandonne", "potence", "panneau_funeraire", "caisses_eventrees" -> {
					// old wood creaking
					sound = r.nextBoolean() ? SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN : SoundEvents.BLOCK_WOODEN_DOOR_OPEN;
					volume = 0.13f;
					pitch = 0.45f + r.nextFloat() * 0.12f;
				}
				case "cercle_rituel", "autel_sacrificiel", "table_necromantique", "groupement_bougies", "sarcophage_entrouvert" -> {
					// magic crackling: a crackle, now and then the hum of a spell
					boolean spell = r.nextInt(3) == 0;
					sound = spell ? sound("block.enchantment_table.use", SoundEvents.BLOCK_FIRE_AMBIENT) : SoundEvents.BLOCK_FIRE_AMBIENT;
					volume = spell ? 0.18f : 0.28f;
					pitch = spell ? 0.6f + r.nextFloat() * 0.2f : 1.2f + r.nextFloat() * 0.3f;
				}
				case "petit_mausolee", "tombes_niche", "tombe_monumentale", "statue_gardien" -> {
					// a spectral breath
					sound = sound("particle.soul_escape", SoundEvents.ENTITY_VEX_AMBIENT);
					volume = 0.45f;
					pitch = 0.5f + r.nextFloat() * 0.15f;
				}
				default -> {
					sound = SoundEvents.BLOCK_BONE_BLOCK_BREAK;
					volume = 0.3f;
					pitch = 0.55f + r.nextFloat() * 0.2f;
				}
			}
		}
		play(world, key, sound, x, y, z, volume, pitch, false);
	}

	/**
	 * One quiet ambient sound of a jungle decoration (1.37.0), or none: creaking ropes and wood (the cage, the lanterns, the
	 * rope bridge, the lookout platform), lapping water (the basin), insects (the baskets); the others are silent.
	 */
	private static void jungleAmbient(World world, String key, double x, double y, double z, Random r) {
		switch (key) {
			case "cage_prisonnier", "lanternes_suspendues", "pont_corde", "plateforme_observation" -> play(world, key,
					r.nextBoolean() ? SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN : SoundEvents.BLOCK_WOODEN_DOOR_OPEN, x, y, z, 0.12f, 0.45f + r.nextFloat() * 0.15f,
					true);
			case "bassin_ancien" -> play(world, key, SoundEvents.BLOCK_WATER_AMBIENT, x, y, z, 0.22f, 0.9f + r.nextFloat() * 0.2f, true);
			case "paniers_tresses" -> play(world, key, sound("block.firefly_bush.idle", sound("entity.bee.loop", SoundEvents.BLOCK_WATER_AMBIENT)), x, y,
					z, 0.12f, 1.3f + r.nextFloat() * 0.3f, true);
			default -> {
				// silent: nothing loud in the jungle
			}
		}
	}

	private static void play(World world, String key, SoundEvent sound, double x, double y, double z, float volume, float pitch, boolean jungle) {
		world.playSoundClient(x, y, z, sound, SoundCategory.AMBIENT, volume, pitch, false);
		sounds++;
		if (jungle) {
			jungleSounds++;
		}
		if (PLAYED.size() < 200) {
			// 1.39.0: a battlefield key comes already prefixed ("bataille_feu_camp")
			PLAYED.add((key.startsWith("bataille_") ? "" : jungle ? "jungle_" : "necro_") + key + ": " + sound.id());
		}
	}
}
