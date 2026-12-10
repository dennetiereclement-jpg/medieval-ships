package fr.medievalships.client.render;

/**
 * 1.49.0 (team O2): the rendering optimisations of 1.49.0, which leave the picture as it was (the same pixels at the same
 * cameras: the in-game bench compares its captures). {@link #legacy} draws as 1.48.1 did, for the bench's before and
 * after in the same run; never set outside the bench.
 * <ul>
 * <li>A quad wholly outside one plane of the view is not written ({@link MeshEmitter}, {@link RenderCulling#PLANES}):
 * in the mesh cells cut by the edge of the view, the rigid groups and the animated bones of every model drawn in the
 * world with the culling on (a cell wholly inside the view is not tested; the others against the planes that cut them,
 * on the quad's first corner first). No pixel can come from such a quad.</li>
 * <li>Furniture blocks out of view are not submitted ({@link #blockOutOfView}).</li>
 * <li>The animated bones of the vessels and the siege engines (and of the other models with keyframes) go through the
 * rigid groups of 1.45.0, like the caravans' ({@code BbModel.rigidGroups}).</li>
 * <li>{@code BbModel.boneDelta} and {@code parentDelta} allocate only their result (always: the same floats as 1.48.1's,
 * {@code BoneDeltaTest}; a switch kept 1.48.1's code out of the callers' inlining and overstated its cost).</li>
 * </ul>
 */
public final class Rendu149 {
	/** The bench's switch: 1.48.1's way of drawing (render thread reads it when a command runs). */
	public static volatile boolean legacy;

	private Rendu149() {
	}

	/** Sets the bench's switch. */
	public static void legacy(boolean on) {
		legacy = on;
	}

	/**
	 * Is the vanilla block about to be submitted at this matrix (drawn from its corner, its unit cube; a model may reach a
	 * block beyond it, hence the box of -1 to 2, besides the culling's margin) out of the frame's view? Never with the
	 * culling off or 1.48.1's way.
	 */
	static boolean blockOutOfView(net.minecraft.client.util.math.MatrixStack matrices) {
		if (legacy || !RenderCulling.active()) {
			return false;
		}
		if (!RenderCulling.visible(matrices.peek().getPositionMatrix(), -1f, -1f, -1f, 2f, 2f, 2f)) {
			RenderStats.blocksOutside++;
			return true;
		}
		return false;
	}
}
