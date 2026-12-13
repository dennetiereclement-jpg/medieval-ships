package fr.medievalships.client.monture;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.WeakHashMap;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;

import fr.medievalships.client.model.MontureAllure;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureSettings;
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
 * <li>la vapeur ou la fumée aux repères {@code smoke_*} (selon {@code fumee} de la fiche), plafonnée par
 * {@code montures.particulesParSeconde} pour chaque monture, plus dense quand la mécanique travaille.</li>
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
	}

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
		}
		if (ms.particules && ms.particulesParSeconde > 0 && f.fumee() != null && !"aucune".equals(f.fumee())) {
			smoke(world, m, f, fx, ratio, ms.particulesParSeconde);
		}
	}

	/** Oublie tout (déconnexion). */
	public static void clear() {
		STATE.clear();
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
		while (fx.smokeDebt >= 1) {
			fx.smokeDebt -= 1;
			double[] s = smokes.get(RANDOM.nextInt(smokes.size()));
			double[] w = pose.toWorld(s[0] + (RANDOM.nextDouble() - 0.5) * 0.1, s[1], s[2] + (RANDOM.nextDouble() - 0.5) * 0.1);
			double up = steam ? 0.06 + 0.05 * busy : 0.04 + 0.03 * busy;
			world.addParticleClient(kind, w[0], w[1], w[2], vx + (RANDOM.nextDouble() - 0.5) * 0.02, up, vz + (RANDOM.nextDouble() - 0.5) * 0.02);
			particles++;
		}
	}
}
