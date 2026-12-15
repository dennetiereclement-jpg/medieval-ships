package fr.medievalships.client.render;

/**
 * 1.54.19 (R25) : ce que l'état de dessin d'un être vivant porte de sa monture (ajouté à {@code LivingEntityRenderState} par
 * un mixin) : la correction de son dessin pour être assis sur le siège tel qu'il est dessiné à cette image
 * ({@link MontureCavalier}) ; null : aucune (il n'est pas sur une monture dessinée, ou elle est à l'arrêt sur le plat).
 */
public interface CavalierRenderState {
	/**
	 * {qx, qy, qz, qw, tx, ty, tz, ax, ay, az} ({@link fr.medievalships.client.model.MontureSiege#passager}) et le cap du corps
	 * pour lequel elle vaut, ou null.
	 */
	float[] medievalships$cavalier();

	void medievalships$setCavalier(float[] correction);
}
