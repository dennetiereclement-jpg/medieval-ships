package fr.medievalships.client.render;

import org.joml.Quaternionf;

import net.minecraft.client.render.entity.state.LivingEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.LivingEntity;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.client.model.MontureSiege;
import fr.medievalships.monture.MontureEntity;

/**
 * 1.54.19 (R25) : le cavalier suit sa monture. Chaque passager vivant d'une monture (le joueur, les autres places, un mob
 * assis) est dessiné attaché au siège tel que {@link MontureRenderer} le dessine à cette image : tourné comme lui (le penché de
 * la moto, le roulis du corps en virage, le corps posé sur le sol, l'escalier, le ressort de la caisse), son point d'attache
 * (le point « véhicule » du passager) posé dessus ({@link MontureSiege}). Branché sur {@code LivingEntityRenderer} par
 * {@code MontureCavalierRendererMixin}.
 *
 * <p>Rendu seulement : sa place réelle ({@code getPassengerAttachmentPos}), les sièges, la caméra (la première personne, la
 * caméra de pilotage) ne changent pas ; seul son modèle penche. Aucune correction si la monture n'est pas animée, est en
 * niveau de détail ou n'a pas été dessinée depuis plus de 2 ticks ; ni à l'arrêt sur le plat. La vieille caravane, les
 * navires et les animaux attelés ne sont pas concernés (ce ne sont pas des montures, ou pas des passagers).
 */
public final class MontureCavalier {
	private static final double[] OUT = new double[MontureSiege.CORRECTION];
	private static final Quaternionf ROTATION = new Quaternionf();

	private MontureCavalier() {
	}

	/** {@code LivingEntityRenderer.updateRenderState}, à la fin : la correction de ce passager à cette image, ou aucune. */
	public static void update(LivingEntity entity, LivingEntityRenderState state, float tickProgress) {
		CavalierRenderState c = (CavalierRenderState) state;
		c.medievalships$setCavalier(null);
		if (!(entity.getVehicle() instanceof MontureEntity m)) {
			return;
		}
		// 1.54.20 : la tête droit devant, le long de la monture, et non là où la souris a tourné sa caméra (comme le cocher
		// des caravanes) ; l'état de dessin seul (tous les joueurs la voient ainsi), ni sa caméra ni ce qu'il vise
		state.relativeHeadYaw = 0f;
		state.pitch = 0f;
		int place = m.seatOf(entity);
		double[] seat = place < 0 ? null : MontureRenderer.seat(m, place);
		if (seat == null) {
			return;
		}
		// la monture à cette image, comme son dessin la place (EntityRenderer.updateRenderState, MontureRenderer.State.yaw)
		double mx = MathHelper.lerp(tickProgress, m.lastRenderX, m.getX());
		double my = MathHelper.lerp(tickProgress, m.lastRenderY, m.getY());
		double mz = MathHelper.lerp(tickProgress, m.lastRenderZ, m.getZ());
		Vec3d a = entity.getVehicleAttachmentPos(m);
		double[] o = OUT;
		if (!MontureSiege.passager(seat, m.getLerpedYaw(tickProgress), mx, my, mz, state.x, state.y, state.z, a.x, a.y, a.z, o)) {
			return;
		}
		float[] f = new float[MontureSiege.CORRECTION + 1];
		for (int i = 0; i < MontureSiege.CORRECTION; i++) {
			f[i] = (float) o[i];
		}
		f[MontureSiege.CORRECTION] = state.bodyYaw; // le cap du corps pour lequel elle vaut (apply)
		c.medievalships$setCavalier(f);
	}

	/**
	 * {@code LivingEntityRenderer.setupTransforms}, au début (le repère du passager : l'origine à ses pieds, les axes du monde,
	 * à son échelle) : son dessin tourné autour de son point d'attache, posé sur le siège dessiné. Rien si son corps a été
	 * tourné depuis (l'aperçu de l'inventaire le tourne vers la souris : la correction, dans les axes du monde, n'y vaut pas).
	 */
	public static void apply(LivingEntityRenderState state, MatrixStack matrices) {
		float[] c = ((CavalierRenderState) state).medievalships$cavalier();
		if (c == null || c[MontureSiege.CORRECTION] != state.bodyYaw) {
			return;
		}
		float k = state.baseScale > 1e-4f ? state.baseScale : 1f;
		matrices.translate(c[4] / k, c[5] / k, c[6] / k);
		matrices.multiply(ROTATION.set(c[0], c[1], c[2], c[3]));
		matrices.translate(c[7] / k, c[8] / k, c[9] / k);
	}

	/** Pour le test en jeu : l'angle de la correction (degrés) et le déplacement du point d'attache (blocs), ou null : aucune. */
	public static double[] lire(LivingEntityRenderState state) {
		float[] c = ((CavalierRenderState) state).medievalships$cavalier();
		if (c == null) {
			return null;
		}
		double v = Math.sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]);
		double dx = c[4] + c[7], dy = c[5] + c[8], dz = c[6] + c[9];
		return new double[] {Math.toDegrees(2 * Math.atan2(v, c[3])), Math.sqrt(dx * dx + dy * dy + dz * dz)};
	}
}
