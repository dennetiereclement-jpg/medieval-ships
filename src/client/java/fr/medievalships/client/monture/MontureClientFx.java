package fr.medievalships.client.monture;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.WeakHashMap;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.SnowBlock;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.fluid.FluidState;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.shape.VoxelShape;

import fr.medievalships.client.model.MontureAllure;
import fr.medievalships.client.model.MontureRoues;
import fr.medievalships.client.render.MontureModels;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureFumeeVue;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureRoulement;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.core.monture.MontureSillage;
import fr.medievalships.core.monture.MontureWind;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;

/**
 * 1.50.0 (équipe F) : ce que chaque client entend et voit d'une monture en plus de ses sons de véhicule (le profil
 * {@code vehicles/sounds/monture_*.json}, joué par {@code VehicleSounds} comme pour les caravanes) :
 *
 * <ul>
 * <li>les sons de la fiche : {@code pas} à chaque foulée (cadence de l'allure, plus fort au galop ; à défaut le pas du
 * bloc sous les pattes), {@code souffle} à la course et après un effort, {@code cri} de temps en temps, {@code meca} (la
 * couche mécanique) plus souvent quand la mécanique travaille ; pour un véhicule attelé, ceux de son animal ; jamais en
 * boucle : intervalles tirés au hasard, hauteur et volume un peu variés ;</li>
 * <li>1.53.0 (R) : pour un véhicule, les sons calés sur son mouvement ({@link MontureRoulement} : le roulement au tour de roue
 * sur le bloc sous les roues, les patins sur la neige et la glace, le halètement de vapeur, la voile selon le vent, le bois qui
 * grince dans les virages et sur les marches), que des événements vanilla ;</li>
 * <li>la vapeur ou la fumée aux repères {@code smoke_*} (selon {@code fumee} de la fiche), plafonnée par
 * {@code montures.particulesParSeconde} pour chaque monture, plus dense quand la mécanique travaille ;</li>
 * <li>1.54.0 (R) : ce que soulèvent les roues et les patins d'un véhicule selon le bloc sous chacun ({@link MontureSillage} :
 * la poussière de la terre sèche et du sable, la neige, les éclaboussures d'un gué ; rien sur la pierre ni le bois), plus
 * dense avec la vitesse, plafonnée par véhicule et pour tous les véhicules à chaque tick ; rien avec les particules
 * « minimales » du jeu, moitié moins avec les « réduites ».</li>
 * </ul>
 * Réglages du client : {@code montures.sons}, {@code montures.volume}, {@code montures.particules}.
 */
public final class MontureClientFx {
	private static final Random RANDOM = new Random();
	private static final Map<String, SoundEvent> SOUNDS = new HashMap<>();
	private static final Map<MontureEntity, Fx> STATE = new WeakHashMap<>();
	/** Les sons de fiche joués et les particules émises depuis le lancement (le test en jeu). */
	public static long soundsPlayed, particles;

	private static final class Fx {
		double lastPhase = Double.NaN, lastAnimalTravel = Double.NaN, animalPhase;
		int criIn = 400 + RANDOM.nextInt(800), souffleIn = 60, mecaIn = 80 + RANDOM.nextInt(120);
		double smokeDebt;
		double effort;
		/** 1.53.0 : les sons du véhicule calés sur son mouvement, et sa forme (lue une fois par génération des fiches). */
		final MontureRoulement.Etat roulement = new MontureRoulement.Etat();
		MontureRoulement.Forme forme;
		int formeGeneration = Integer.MIN_VALUE;
		/** 1.54.0 : les particules des roues et des patins : la dette, les appuis lus (de quel modèle), le sol sous chacun. */
		final MontureSillage.Etat sillage = new MontureSillage.Etat();
		MontureRoues appuisDe;
		double[][] appuis = new double[0][];
		MontureSillage.Sol[] sols = new MontureSillage.Sol[0];
		double[] sx = new double[0], sy = new double[0], sz = new double[0];
		BlockState[] blocs = new BlockState[0];
	}

	/** 1.53.0 : où jouer les sons de {@link MontureRoulement} (un seul : le tick du client). */
	private static final class Sortie implements MontureRoulement.Sortie {
		ClientWorld world;
		ShipPose pose;
		float volume;

		@Override
		public void son(MontureRoulement.Genre genre, String son, double x, double y, double z, float vol, float hauteur) {
			double[] w = pose.toWorld(x, y + 0.1, z);
			if (son == null) {
				blockStep(world, w[0], w[1], w[2], vol * volume, hauteur);
			} else {
				play(world, son, w[0], w[1], w[2], vol * volume, hauteur);
			}
		}
	}

	private static final Sortie SORTIE = new Sortie();

	private MontureClientFx() {
	}

	/** Chaque tick du client, pour chaque monture du monde ({@link MontureEntity#clientTicker}). */
	public static void tick(MontureEntity m) {
		MontureFiche f = m.fiche();
		if (f == null || !(m.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		MontureSettings ms = ConfigManager.server().montures;
		Fx fx = STATE.computeIfAbsent(m, k -> new Fx());
		double speed = m.forwardSpeed();
		double ratio = Math.min(1, Math.abs(speed) / Math.max(1e-3, m.topSpeed()));
		fx.effort += ((ratio > 0.6 ? 1 : 0) - fx.effort) * 0.02;
		if (ms.sons && ms.volume > 0) {
			sounds(world, m, f, fx, ratio, (float) ms.volume);
			if (f.sorte().vehicule()) {
				vehicle(world, m, f, fx, ratio, (float) ms.volume, ms);
			}
		}
		if (ms.particules && ms.particulesParSeconde > 0 && f.fumee() != null && !"aucune".equals(f.fumee())) {
			smoke(world, m, f, fx, ratio, ms.particulesParSeconde);
		}
		if (f.sorte().vehicule()) {
			if (ms.particules && ms.particulesParSeconde > 0) {
				wheels(world, m, f, fx, ms.particulesParSeconde);
			} else {
				fx.sillage.reset();
			}
		}
	}

	/** Oublie tout (déconnexion). */
	public static void clear() {
		STATE.clear();
		SOLS.clear();
		COULEURS.clear();
		MIETTES.clear();
	}

	/** 1.54.0 : ce véhicule fait-il ses propres éclaboussures sous ses roues et ses patins (le gué de {@code MontureVieClient} pas) ? */
	public static boolean ownSplashes(MontureFiche f) {
		return f != null && f.sorte().vehicule() && (f.allure() == MontureFiche.Allure.ROUES || f.allure() == MontureFiche.Allure.PATINS);
	}

	// ------------------------------------------------------------------ sons

	private static void sounds(ClientWorld world, MontureEntity m, MontureFiche f, Fx fx, double ratio, float volume) {
		ShipPose pose = m.pose();
		MontureFiches.Entry ae = MontureFiches.animal(f);
		MontureFiche voice = f.sorte() == MontureFiche.Sorte.ANIMAL ? f : ae == null ? null : ae.fiche();
		// les foulées (1.51.0, allures) : un bruit quand un pied se pose, à la phase où le rendu le pose (celle que l'entité
		// compte) : quatre temps au pas, deux au trot et à l'amble, des battues rapprochées au galop, en piétinant sur place ;
		// plus fort aux allures vives, plus grave et plus fort pour les lourds
		if (voice != null) {
			double phase;
			double ax = 0, az = 0;
			if (voice == f) {
				phase = m.gaitPhase(1f);
			} else {
				phase = m.animalGaitPhase(1f);
				MontureFiches.Entry own = MontureFiches.get(f.id());
				if (own != null) {
					List<double[]> pos = MontureMotion.animalPositions(f, own.info());
					if (!pos.isEmpty()) {
						ax = pos.get(0)[0];
						az = pos.get(0)[2];
					}
				}
			}
			if (!Double.isNaN(fx.lastPhase) && phase > fx.lastPhase && phase - fx.lastPhase < 1.5) {
				MontureAllure.Style style = MontureAllure.style(voice);
				double vr = voice == f ? ratio : MontureAllure.animalRatio(f, voice, ratio);
				double walk = MontureAllure.walkRatio(voice);
				int down = MontureAllure.touchdowns(style, vr, walk, fx.lastPhase, phase);
				if (down != 0) {
					// 1.52.0 : le volume et la hauteur selon le poids de l'animal (sa famille, ses pattes) ; la voix de la fiche une
					// fois par battue (deux pieds posés ensemble, le trot, l'amble : un peu plus fort), et chaque pied posé sonne sur
					// le bloc qui est sous lui
					MontureAllure.Moteur eng = voice == f ? m.gaitEngine : m.animalGaitEngine;
					double weight = MontureAllure.weight(style, eng != null ? eng.legLength() : 1);
					double vol = MontureAllure.stepVolume(style, vr, walk, weight);
					double pitch = MontureAllure.stepPitch(style, weight);
					String pas = voice.son("pas");
					if (pas != null) {
						double[] w = pose.toWorld(ax, 0.1, az);
						play(world, pas, w[0], w[1], w[2], (float) (vol * (Integer.bitCount(down) > 1 ? 1.2 : 1.0)) * volume, (float) (pitch + 0.12 * RANDOM.nextDouble()));
					}
					double[] rest = new double[2];
					for (int i = 0; i < 4; i++) {
						if ((down & (1 << i)) == 0) {
							continue;
						}
						double fxx = ax, fzz = az;
						if (eng != null && eng.footRest(i, rest)) {
							fxx += rest[0];
							fzz += rest[1];
						}
						double[] w = pose.toWorld(fxx, 0.1, fzz);
						blockStep(world, w[0], w[1], w[2], (float) (vol * (pas != null ? 0.6 : 1.0)) * volume, (float) (pitch + 0.1 * RANDOM.nextDouble()));
					}
				}
			}
			fx.lastPhase = phase;
			// le souffle : à la course (et un peu après), au repos de temps en temps
			if (--fx.souffleIn <= 0) {
				String souffle = voice.son("souffle");
				boolean hard = ratio > 0.6 || fx.effort > 0.4;
				if (souffle != null && (hard || RANDOM.nextInt(4) == 0)) {
					double[] w = pose.toWorld(ax, 1.2, az);
					play(world, souffle, w[0], w[1], w[2], (float) (0.35 + 0.3 * Math.max(ratio, fx.effort)) * volume, 0.92f + RANDOM.nextFloat() * 0.16f);
				}
				fx.souffleIn = hard ? 50 + RANDOM.nextInt(50) : 160 + RANDOM.nextInt(200);
			}
			// le cri : rare (de 30 à 90 secondes)
			if (--fx.criIn <= 0) {
				String cri = voice.son("cri");
				if (cri != null) {
					double[] w = pose.toWorld(ax, 1.4, az);
					play(world, cri, w[0], w[1], w[2], 0.55f * volume, 0.9f + RANDOM.nextFloat() * 0.2f);
				}
				fx.criIn = 600 + RANDOM.nextInt(1200);
			}
		}
		// la couche mécanique de la fiche (la monture, sinon son animal) : plus souvent quand la mécanique travaille
		if (--fx.mecaIn <= 0) {
			String meca = f.son("meca");
			if (meca == null && voice != null) {
				meca = voice.son("meca");
			}
			if (meca != null) {
				double[] w = pose.toWorld(0, 0.9, 0);
				play(world, meca, w[0], w[1], w[2], (float) (0.22 + 0.2 * Math.max(ratio, m.engine())) * volume, 0.9f + RANDOM.nextFloat() * 0.2f);
			}
			double busy = Math.max(ratio, m.engine());
			fx.mecaIn = (int) (90 + RANDOM.nextInt(140) - 60 * busy);
		}
	}

	/**
	 * 1.53.0 (R) : les sons d'un véhicule calés sur son mouvement : le chemin parcouru (les tours de roue), le virage, le châssis
	 * posé par le rendu (les marches ; rien s'il n'est plus dessiné), le sol sous ses roues arrière, le vent.
	 */
	private static void vehicle(ClientWorld world, MontureEntity m, MontureFiche f, Fx fx, double ratio, float volume, MontureSettings ms) {
		if (fx.formeGeneration != MontureFiches.generation()) {
			MontureFiches.Entry e = MontureFiches.get(f.id());
			fx.forme = e == null ? null : MontureRoulement.of(f, e.info());
			fx.formeGeneration = MontureFiches.generation();
		}
		MontureRoulement.Forme fo = fx.forme;
		if (fo == null) {
			return;
		}
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.gameRenderer == null || mc.gameRenderer.getCamera() == null
				|| mc.gameRenderer.getCamera().getCameraPos().squaredDistanceTo(m.getX(), m.getY(), m.getZ()) > 48 * 48) {
			fx.roulement.reset();
			return;
		}
		ShipPose pose = m.pose();
		double[] tp = m.terrainPose;
		boolean drawn = m.age - m.terrainPoseAge <= 2;
		double pitch = !drawn ? Double.NaN : tp != null ? tp[0] : 0, roll = !drawn ? Double.NaN : tp != null ? tp[1] : 0;
		double vent = 0, voile = 0;
		if (fo.voile()) {
			MontureWind.Wind w = MontureWind.at(world.getTime(), world.getRainGradient(1f), world.getThunderGradient(1f), ms.ventRotationMinutes, ms.ventForce);
			vent = w.strength();
			voile = m.engine();
		}
		MontureRoulement.Sol sol = ground(world, pose.toWorld(0, 0, fo.arriere()));
		SORTIE.world = world;
		SORTIE.pose = pose;
		SORTIE.volume = volume;
		MontureRoulement.tick(fx.roulement, fo, m.travelled(1f), m.forwardSpeed(), ratio, m.turnRight(), m.engine(), pitch, roll, sol, vent, voile, RANDOM, SORTIE);
	}

	/** 1.53.0 : le sol sous ce point (la neige, la glace, autre chose, rien : en l'air ou sur l'eau). */
	private static MontureRoulement.Sol ground(ClientWorld world, double[] w) {
		BlockPos.Mutable p = new BlockPos.Mutable();
		for (int k = 0; k <= 2; k++) {
			p.set(Math.floor(w[0]), Math.floor(w[1] - 0.01) - k, Math.floor(w[2]));
			BlockState s = world.getBlockState(p);
			if (s.isAir() || !s.getFluidState().isEmpty()) {
				continue;
			}
			if (s.isOf(Blocks.SNOW) || s.isOf(Blocks.SNOW_BLOCK) || s.isOf(Blocks.POWDER_SNOW)) {
				return MontureRoulement.Sol.NEIGE;
			}
			return s.isIn(BlockTags.ICE) ? MontureRoulement.Sol.GLACE : MontureRoulement.Sol.AUTRE;
		}
		return MontureRoulement.Sol.AUCUN;
	}

	private static void play(ClientWorld world, String id, double x, double y, double z, float volume, float pitch) {
		SoundEvent e = event(id);
		if (e == null) {
			return;
		}
		soundsPlayed++;
		world.playSoundClient(x, y, z, e, SoundCategory.NEUTRAL, Math.max(0, Math.min(2f, volume)), Math.max(0.5f, Math.min(2f, pitch)), false);
	}

	@Nullable
	private static SoundEvent event(String id) {
		return SOUNDS.computeIfAbsent(id, k -> {
			Identifier i = Identifier.tryParse(k);
			return i == null ? null : SoundEvent.of(i);
		});
	}

	private static void blockStep(ClientWorld world, double x, double y, double z, float volume, float pitch) {
		BlockPos.Mutable p = new BlockPos.Mutable();
		for (int k = 0; k <= 2; k++) {
			p.set(Math.floor(x), Math.floor(y - 0.2) - k, Math.floor(z));
			BlockState s = world.getBlockState(p);
			if (!s.isAir() && s.getFluidState().isEmpty()) {
				BlockSoundGroup g = s.getSoundGroup();
				soundsPlayed++;
				world.playSoundClient(x, y, z, g.getStepSound(), SoundCategory.NEUTRAL, volume * g.getVolume() * 0.7f, pitch * g.getPitch(), false);
				return;
			}
		}
	}

	// ------------------------------------------------------------------ roues et patins (1.54.0, R)

	/** Les particules de roues et de patins émises depuis le lancement (le test en jeu). */
	public static long wheelParticles;
	private static final MontureSillage.Budget BUDGET = new MontureSillage.Budget();
	/** Par bloc : ce qu'il fait voler (sec, sous la pluie), la couleur de sa poussière ; par état : ses miettes. Appris une fois. */
	private static final Map<Block, MontureSillage.Sol[]> SOLS = new IdentityHashMap<>();
	private static final Map<Block, Integer> COULEURS = new IdentityHashMap<>();
	private static final Map<BlockState, ParticleEffect> MIETTES = new IdentityHashMap<>();
	private static final Map<Integer, DustParticleEffect[]> POUSSIERES = new HashMap<>();
	private static final ParticleEffect NEIGE = new BlockStateParticleEffect(ParticleTypes.BLOCK, Blocks.SNOW_BLOCK.getDefaultState());
	private static final BlockPos.Mutable WPOS = new BlockPos.Mutable();

	/**
	 * Ce que soulèvent les roues et les patins d'un véhicule dessiné, près de la caméra, qui roule sur le sol : le bloc sous
	 * chaque appui ({@link MontureRoues#contact}), le débit de chacun selon la vitesse, le plafond du véhicule et le budget de
	 * tous ({@link MontureSillage}), les appuis servis tour à tour.
	 */
	private static void wheels(ClientWorld world, MontureEntity m, MontureFiche f, Fx fx, double perSecond) {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.options == null || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return;
		}
		int mode = mc.options.getParticles().getValue().ordinal();
		double v = m.forwardSpeed() * 20;
		if (mode >= 2 || m.age - m.terrainPoseAge > 2 || m.air() > 0.5 || Math.abs(v) < MontureSillage.V_MIN
				|| mc.gameRenderer.getCamera().getCameraPos().squaredDistanceTo(m.getX(), m.getY(), m.getZ()) > 40 * 40) {
			fx.sillage.reset();
			return;
		}
		MontureModels.Model model = MontureModels.of(f);
		MontureRoues ro = model == null ? null : model.rig().roues();
		if (ro == null) {
			return;
		}
		if (fx.appuisDe != ro) {
			List<double[]> list = new java.util.ArrayList<>();
			double[] c = new double[4];
			for (int i = 0; i < ro.supports(); i++) {
				if (ro.contact(i, c)) {
					list.add(c.clone());
				}
			}
			int n = list.size();
			fx.appuis = list.toArray(new double[0][]);
			fx.sols = new MontureSillage.Sol[n];
			fx.sx = new double[n];
			fx.sy = new double[n];
			fx.sz = new double[n];
			fx.blocs = new BlockState[n];
			fx.appuisDe = ro;
		}
		int n = fx.appuis.length;
		if (n == 0) {
			return;
		}
		ShipPose pose = m.pose();
		double dir = Math.signum(v);
		WPOS.set(Math.floor(m.getX()), Math.floor(m.getY() + 2), Math.floor(m.getZ()));
		boolean wet = world.isRaining() && world.hasRain(WPOS);
		double total = 0;
		for (int i = 0; i < n; i++) {
			double[] a = fx.appuis[i];
			boolean patin = a[3] > 0;
			// derrière une roue, là où sa jante quitte le sol ; sous un patin, à son bout
			double[] w = pose.toWorld(a[0], 0, a[1] - (patin ? 0 : dir * a[2] * 0.6));
			fx.sols[i] = under(world, w[0], m.getY(), w[2], wet, fx, i);
			total += MontureSillage.debit(fx.sols[i], patin, v);
		}
		int count = MontureSillage.tick(fx.sillage, total, MontureSillage.plafond(perSecond, mode == 1 ? 0.5 : 1));
		count = BUDGET.prendre(world.getTime(), count);
		if (count <= 0) {
			return;
		}
		double yaw = Math.toRadians(m.getYaw());
		double bx = Math.sin(yaw) * dir, bz = -Math.cos(yaw) * dir; // vers l'arrière, monde
		for (int k = 0; k < count; k++) {
			int i = -1;
			for (int j = 0; j < n; j++) {
				int q = fx.sillage.suivant(n);
				if (fx.sols[q] != MontureSillage.Sol.RIEN) {
					i = q;
					break;
				}
			}
			if (i < 0) {
				return;
			}
			emit(world, fx.sols[i], fx.appuis[i][3] > 0, fx.sx[i], fx.sy[i], fx.sz[i], fx.blocs[i], bx, bz, Math.min(1, Math.abs(v) / MontureSillage.V_PLEIN));
		}
	}

	/**
	 * Le sol sous un appui (de la hauteur du véhicule à trois blocs dessous) : ce qu'il fait voler, et où (le dessus du bloc,
	 * la surface de l'eau) dans {@code fx}. Une eau peu profonde éclabousse, une eau profonde rien.
	 */
	private static MontureSillage.Sol under(ClientWorld world, double x, double y, double z, boolean wet, Fx fx, int i) {
		fx.sx[i] = x;
		fx.sz[i] = z;
		fx.blocs[i] = null;
		int bx = (int) Math.floor(x), bz = (int) Math.floor(z), top = (int) Math.floor(y + 0.5);
		for (int by = top; by >= top - 3; by--) {
			WPOS.set(bx, by, bz);
			BlockState s = world.getBlockState(WPOS);
			FluidState fl = s.getFluidState();
			if (!fl.isEmpty()) {
				if (!fl.isIn(FluidTags.WATER)) {
					return MontureSillage.Sol.RIEN;
				}
				fx.sy[i] = by + fl.getHeight(world, WPOS);
				WPOS.set(bx, by + 1, bz);
				return world.getFluidState(WPOS).isIn(FluidTags.WATER) ? MontureSillage.Sol.RIEN : MontureSillage.Sol.EAU;
			}
			if (s.isAir()) {
				continue;
			}
			if (s.isOf(Blocks.SNOW)) {
				fx.sy[i] = by + s.get(SnowBlock.LAYERS) / 8.0;
				return MontureSillage.Sol.NEIGE;
			}
			VoxelShape shape = s.getCollisionShape(world, WPOS);
			if (shape.isEmpty() && !s.isOf(Blocks.POWDER_SNOW)) {
				continue; // l'herbe haute, les fleurs : le sol est dessous
			}
			fx.sy[i] = by + (shape.isEmpty() ? 1 : shape.getMax(Direction.Axis.Y));
			fx.blocs[i] = s;
			return solOf(s.getBlock(), wet);
		}
		return MontureSillage.Sol.RIEN;
	}

	private static MontureSillage.Sol solOf(Block b, boolean wet) {
		MontureSillage.Sol[] c = SOLS.get(b);
		if (c == null) {
			String id = Registries.BLOCK.getId(b).toString();
			c = new MontureSillage.Sol[] {MontureSillage.sol(id, false, false), MontureSillage.sol(id, false, true)};
			SOLS.put(b, c);
			COULEURS.put(b, MontureSillage.couleur(id));
		}
		return c[wet ? 1 : 0];
	}

	/** Une particule de ce sol, vers l'arrière ({@code bx, bz}), plus vive avec la vitesse ({@code k} : 0..1). */
	private static void emit(ClientWorld world, MontureSillage.Sol sol, boolean patin, double x, double y, double z, BlockState bloc, double bx, double bz,
			double k) {
		double ox = (RANDOM.nextDouble() - 0.5) * 0.4, oz = (RANDOM.nextDouble() - 0.5) * 0.4;
		switch (sol) {
			case POUSSIERE -> {
				Integer rgb = bloc == null ? null : COULEURS.get(bloc.getBlock());
				if (bloc != null && RANDOM.nextInt(4) == 0) {
					// une miette du sol, projetée
					world.addParticleClient(miette(bloc), x + ox, y + 0.05, z + oz, bx * 0.08 * k, 0.1 + 0.08 * RANDOM.nextDouble(), bz * 0.08 * k);
				} else if (rgb != null && rgb != 0) {
					// la poussière (elle ne garde qu'un dixième de la vitesse donnée) : elle monte et traîne derrière
					boolean large = RANDOM.nextDouble() < 0.3 + 0.3 * k;
					world.addParticleClient(dust(rgb, large), x + ox, y + 0.05 + RANDOM.nextDouble() * 0.3, z + oz, bx * (0.4 + 0.8 * k),
							0.3 + RANDOM.nextDouble() * 0.4, bz * (0.4 + 0.8 * k));
				}
			}
			case NEIGE -> {
				if (RANDOM.nextInt(3) == 0) {
					world.addParticleClient(NEIGE, x + ox, y + 0.05, z + oz, bx * 0.1 * k, 0.12 + 0.1 * RANDOM.nextDouble(), bz * 0.1 * k);
				} else {
					double up = (patin ? 0.08 : 0.05) + 0.06 * RANDOM.nextDouble();
					world.addParticleClient(ParticleTypes.SNOWFLAKE, x + ox, y + 0.1, z + oz, bx * (0.06 + 0.1 * k) + (RANDOM.nextDouble() - 0.5) * 0.04, up,
							bz * (0.06 + 0.1 * k) + (RANDOM.nextDouble() - 0.5) * 0.04);
				}
			}
			case EAU -> world.addParticleClient(ParticleTypes.SPLASH, x + ox, y + 0.05, z + oz, bx * 0.1 * k + (RANDOM.nextDouble() - 0.5) * 0.06,
					0.12 + 0.12 * RANDOM.nextDouble(), bz * 0.1 * k + (RANDOM.nextDouble() - 0.5) * 0.06);
			default -> {
				return;
			}
		}
		wheelParticles++;
		particles++;
	}

	private static ParticleEffect miette(BlockState s) {
		ParticleEffect e = MIETTES.get(s);
		if (e == null) {
			e = new BlockStateParticleEffect(ParticleTypes.BLOCK, s);
			MIETTES.put(s, e);
		}
		return e;
	}

	/** La poussière d'une couleur de sol, petite ou grande : un peu plus claire que le sol (elle s'en détache). */
	private static DustParticleEffect dust(int rgb, boolean large) {
		DustParticleEffect[] d = POUSSIERES.get(rgb);
		if (d == null) {
			int r = rgb >> 16 & 0xFF, g = rgb >> 8 & 0xFF, b = rgb & 0xFF;
			int light = (r + (255 - r) * 3 / 10) << 16 | (g + (255 - g) * 3 / 10) << 8 | b + (255 - b) * 3 / 10;
			d = new DustParticleEffect[] {new DustParticleEffect(light, 1.6f), new DustParticleEffect(light, 2.6f)};
			POUSSIERES.put(rgb, d);
		}
		return d[large ? 1 : 0];
	}

	// ------------------------------------------------------------------ fumée

	private static void smoke(ClientWorld world, MontureEntity m, MontureFiche f, Fx fx, double ratio, double perSecond) {
		MontureFiches.Entry e = MontureFiches.get(f.id());
		if (e == null || e.info().smokes().isEmpty()) {
			return;
		}
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.gameRenderer == null || mc.gameRenderer.getCamera() == null
				|| mc.gameRenderer.getCamera().getCameraPos().squaredDistanceTo(m.getX(), m.getY(), m.getZ()) > 48 * 48) {
			return;
		}
		double busy = Math.max(ratio, m.engine());
		fx.smokeDebt += Math.min(80, perSecond) / 20.0 * (0.25 + 0.75 * busy);
		if (fx.smokeDebt < 1) {
			return;
		}
		List<double[]> smokes = e.info().smokes();
		boolean steam = f.fumee().startsWith("vap");
		ParticleEffect kind = steam ? ParticleTypes.CLOUD : f.fumee().startsWith("noir") || f.fumee().startsWith("charb") ? ParticleTypes.LARGE_SMOKE : ParticleTypes.SMOKE;
		ShipPose pose = m.pose();
		double fwd = m.forwardSpeed();
		double yawRad = Math.toRadians(m.getYaw());
		// la fumée suit un peu la monture (la moitié de sa vitesse, blocs par tick) puis traîne derrière
		double vx = -Math.sin(yawRad) * fwd * 0.5, vz = Math.cos(yawRad) * fwd * 0.5;
		MontureFumeeVue.Genre genre = MontureFumeeVue.Genre.of(f.fumee());
		MontureFumeeVue vue = vuePilote(m, genre);
		// 1.54.11 (R17) : chez tout le monde, la vapeur qui passerait près des pieds d'un cavalier part en fumée blanche (le
		// nuage du jeu descendrait jusqu'à eux : la vapeur de la grue tombait au sol)
		double[] vitesse = vitesse(m);
		List<double[]> pieds = pieds(m);
		while (fx.smokeDebt >= 1) {
			fx.smokeDebt -= 1;
			double[] s = smokes.get(RANDOM.nextInt(smokes.size()));
			double[] w = pose.toWorld(s[0] + (RANDOM.nextDouble() - 0.5) * 0.1, s[1], s[2] + (RANDOM.nextDouble() - 0.5) * 0.1);
			double up = steam ? 0.06 + 0.05 * busy : 0.04 + 0.03 * busy;
			double px = vx + (RANDOM.nextDouble() - 0.5) * 0.02, pz = vz + (RANDOM.nextDouble() - 0.5) * 0.02;
			// R21 : une vapeur qui part en fumée blanche en lance une bouffée (MontureFumeeVue.BLANCHES), pas un seul flocon
			for (double[] q : MontureFumeeVue.bouffee(vue, genre, w[0], w[1], w[2], px, up, pz, vitesse, pieds, RANDOM)) {
				world.addParticleClient(q[6] > 0 ? ParticleTypes.WHITE_SMOKE : kind, q[0], q[1], q[2], q[3], q[4], q[5]);
				particles++;
			}
		}
	}

	/** 1.54.11 (R17) : la vitesse de la monture (blocs par tick, dans le monde). */
	static double[] vitesse(MontureEntity m) {
		double yawRad = Math.toRadians(m.getYaw()), fwd = m.forwardSpeed();
		return new double[] {-Math.sin(yawRad) * fwd, 0, Math.cos(yawRad) * fwd};
	}

	/** 1.54.11 (R17) : les pieds de ses cavaliers (leurs positions), que le nuage du jeu irait chercher. */
	static List<double[]> pieds(MontureEntity m) {
		List<double[]> out = new ArrayList<>();
		for (Entity p : m.getPassengerList()) {
			out.add(new double[] {p.getX(), p.getY(), p.getZ()});
		}
		return out;
	}

	/**
	 * 1.54.2 (équipe R) : chez le joueur qui pilote {@code m}, et seulement chez lui, ce qui garde sa fumée loin de sa caméra
	 * ({@link MontureFumeeVue}) ; null chez les autres (passagers, passants : la fumée comme avant). La caméra n'est pas
	 * touchée : on lit seulement où elle est.
	 */
	@Nullable
	static MontureFumeeVue vuePilote(MontureEntity m, MontureFumeeVue.Genre genre) {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.player == null || !m.isDriver(mc.player) || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return null;
		}
		Vec3d eye = mc.gameRenderer.getCamera().getCameraPos();
		Vec3d focus = m.cameraFocus(1f);
		double yawRad = Math.toRadians(m.getYaw()), fwd = m.forwardSpeed();
		double[] vitesse = {-Math.sin(yawRad) * fwd, 0, Math.cos(yawRad) * fwd};
		double[] cote = {Math.cos(yawRad), Math.sin(yawRad)};
		return new MontureFumeeVue(genre, new double[] {eye.x, eye.y, eye.z}, vitesse, cote, MontureFumeeVue.rayon(eye.distanceTo(focus)));
	}
}
