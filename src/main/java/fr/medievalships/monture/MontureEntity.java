package fr.medievalships.monture;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityDimensions;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.PositionInterpolator;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.PlayerInput;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import net.minecraft.world.explosion.Explosion;

import fr.medievalships.caravan.CaravanInputLatch;
import fr.medievalships.caravan.CaravanTerrain;
import fr.medievalships.client.model.MontureAllure;
import fr.medievalships.client.model.MontureEffort;
import fr.medievalships.client.model.MontureRig;
import fr.medievalships.core.ServerSettings;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.VehicleFraming;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanSlope;
import fr.medievalships.core.caravan.CaravanSeating;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.core.monture.MontureWind;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.tent.Seats;
import fr.medievalships.vehicle.PilotedVehicle;
import fr.medievalships.vehicle.VehicleDimensions;

/**
 * 1.50.0 (équipe F) : une monture, animal ou véhicule, invoquée par son propriétaire. Un seul type d'entité
 * ({@code medievalships:monture}) pour toutes : la fiche ({@link MontureFiche}) dit ce qu'elle est, son modèle où sont ses
 * places. Un véhicule attelé et ses animaux sont une seule entité : les animaux sont dessinés et animés à leurs places,
 * raides, sans jamais se détacher, et comptent dans les collisions.
 *
 * <p>Comme une caravane ({@code CaravanEntity}) : jamais enregistrée, invulnérable, ni poussée ni poussante, elle ne passe
 * pas les portails ; le mouvement est celui du serveur ({@link MontureMotion}), le conducteur n'envoie que ses touches (les
 * paliers des caravanes, {@link CaravanGears}) ; le client interpole sa position sur trois ticks et reçoit son lacet exact.
 * Elle est un {@link PilotedVehicle} : la caméra de pilotage et les sons de véhicule des caravanes la prennent telle quelle.
 *
 * <p>Valeurs synchronisées (le minimum) : la fiche, le propriétaire, les places, le lacet, la vitesse, la vitesse de pointe,
 * la mécanique (pression, régime, voile, effort), le dernier choc et son instant.
 */
public class MontureEntity extends Entity implements PilotedVehicle {
	private static final TrackedData<String> FICHE = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.STRING);
	private static final TrackedData<String> OWNER = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.STRING);
	/** "entityId:place,..." des passagers (les clients les placent et savent qui conduit). */
	private static final TrackedData<String> SEATS = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.STRING);
	private static final TrackedData<Float> YAW = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> SPEED = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> TOP = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> ENGINE = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> IMPACT = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Long> IMPACT_TIME = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.LONG);
	// 1.51.0 (équipe Z) : le principe « Zelda » (MontureVie) : la dernière réaction (MontureSignal.cue) et son instant, l'état
	// de conduite empaqueté (MontureSignal.etat), le niveau du lien (-1 : aucun) et la destination ("x z", "" : aucune)
	private static final TrackedData<Integer> Z_CUE = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Long> Z_CUE_TIME = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.LONG);
	private static final TrackedData<Integer> Z_ETAT = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Float> Z_LIEN = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<String> Z_DEST = DataTracker.registerData(MontureEntity.class, TrackedDataHandlerRegistry.STRING);

	/** Client : appelé à chaque tick de chaque monture (sons, fumée), posé par le client. */
	public static volatile Consumer<MontureEntity> clientTicker;

	/** Les données du rendu pour cette monture (client seulement). */
	@Nullable
	public Object renderData;
	/** 1.51.0 (équipe Z) : ce que le client garde des réactions de cette monture (client seulement). */
	@Nullable
	public Object vieClient;
	/**
	 * 1.51.0 (allures) : les pattes du modèle de la monture et de son animal attelé, posées par le rendu (client seulement) ;
	 * la phase des allures avance alors de la foulée de ces pattes (ses pieds posés ne glissent pas), sinon de celle que dit
	 * la fiche.
	 */
	@Nullable
	public volatile MontureAllure.Moteur gaitEngine, animalGaitEngine;
	/**
	 * 1.52.0 (allures) : le corps posé sur le sol tel que le client le dessine ({@link MontureAllure.Moteur#terrainPose}) :
	 * le cavalier suit sa selle ; null : à plat (le serveur, une monture loin ou sans pattes). {@code terrainPoseAge} : l'âge
	 * de l'entité quand elle a été dessinée (une monture qui n'est plus dessinée, hors du champ de vue, ne penche plus la selle).
	 */
	public volatile double[] terrainPose;
	public volatile int terrainPoseAge;

	// ---- serveur
	@Nullable
	private UUID owner;
	private String ownerName = "";
	@Nullable
	private MontureMotion motion;
	private int motionGeneration = -1;
	@Nullable
	private Object motionSettings;
	private final CaravanGears gears = new CaravanGears();
	/** 1.51.0 (équipe Z) : le principe « Zelda » (le sifflet, l'élan, la route, le lien, la peur, la destination...). */
	private final MontureVie vie = new MontureVie(this);
	private final int[] seatEntity = {-1, -1, -1, -1, -1};
	private int pendingSeat = -1;
	private final Map<Integer, Integer> lastSeat = new HashMap<>();
	/** Pourquoi elle part (renvoi, remplacee...) et l'API l'a-t-elle appris (une fois). */
	@Nullable
	String dismissReason;
	boolean dismissHeard;
	private float yawDelta;
	/** Les essais (le test en jeu) : ticks bloquée, distance parcourue, sauts, temps sur la neige. */
	private int blockedTicks;
	private double travelledTotal;
	private double lastTerrainFactor = 1.0;

	// ---- client
	private final PositionInterpolator interpolator = new YawKeepingInterpolator(this);
	private final Map<Integer, Integer> clientSeats = new HashMap<>();
	private String parsedSeats = "";
	private boolean clientStarted;
	private double travelledClient, lastTravelledClient;
	private double phaseClient, lastPhaseClient;
	private double animalPhaseClient, lastAnimalPhaseClient, animalPivotClient;
	private int animalPivotGeneration = -1;
	private double gearClient, lastGearClient;
	private double boomClient, lastBoomClient;
	/** R21 : la voile a pris son angle à l'apparition de la monture chez ce client. */
	private boolean boomStarted;
	private double steerClient, airClient, accelClient;
	private float turnClient, lastSpeedClient;
	private double lastYClient;
	/** 1.54.0 (R) : l'effort de l'animal attelé (client), la pente sous le véhicule, le poids du véhicule pour son attelage. */
	private final MontureEffort animalEffortClient = new MontureEffort();
	private final CaravanSlope slopeClient = new CaravanSlope();
	private double chargeClient = 0.5;
	private int chargeGeneration = Integer.MIN_VALUE;

	// ---- les deux côtés
	private int entryGeneration = -1;
	@Nullable
	private MontureFiches.Entry entry;
	@Nullable
	private MontureMotion.Params shape;
	@Nullable
	private Object cameraKey;
	@Nullable
	private Object cameraKeyFiche, cameraKeySettings;

	public MontureEntity(EntityType<? extends MontureEntity> type, World world) {
		super(type, world);
	}

	// ------------------------------------------------------------------ données

	@Override
	protected void initDataTracker(DataTracker.Builder builder) {
		builder.add(FICHE, "");
		builder.add(OWNER, "");
		builder.add(SEATS, "");
		builder.add(YAW, 0f);
		builder.add(SPEED, 0f);
		builder.add(TOP, 0.4f);
		builder.add(ENGINE, 0f);
		builder.add(IMPACT, 0f);
		builder.add(IMPACT_TIME, -1L);
		builder.add(Z_CUE, 0); // 1.51.0 (équipe Z)
		builder.add(Z_CUE_TIME, -1L);
		builder.add(Z_ETAT, 0);
		builder.add(Z_LIEN, -1f);
		builder.add(Z_DEST, "");
	}

	@Override
	protected void readCustomData(ReadView view) {
	}

	@Override
	protected void writeCustomData(WriteView view) {
	}

	/** Jamais écrite dans le tronçon ni dans les données d'un joueur : une monture ne survit pas à la session de son propriétaire. */
	@Override
	public boolean shouldSave() {
		return false;
	}

	@Override
	public boolean saveSelfData(WriteView view) {
		return false;
	}

	/** L'id de sa fiche. */
	public String ficheId() {
		return dataTracker.get(FICHE);
	}

	/** Sa fiche et son modèle (relus quand les fiches changent), ou null : fiche inconnue. */
	@Nullable
	public MontureFiches.Entry entry() {
		int g = MontureFiches.generation();
		if (g != entryGeneration) {
			entryGeneration = g;
			entry = MontureFiches.get(ficheId());
			shape = null;
		}
		if (entry == null && !ficheId().isEmpty()) {
			entry = MontureFiches.get(ficheId());
		}
		return entry;
	}

	@Nullable
	public MontureFiche fiche() {
		MontureFiches.Entry e = entry();
		return e == null ? null : e.fiche();
	}

	/** Les boîtes et les points de sol de la monture (et de ses animaux), sans les vitesses. */
	@Nullable
	public MontureMotion.Params shape() {
		MontureFiches.Entry e = entry();
		if (e == null) {
			return null;
		}
		MontureMotion.Params s = shape;
		if (s == null) {
			MontureFiches.Entry a = MontureFiches.animal(e.fiche());
			s = shape = MontureMotion.Params.of(e.fiche(), e.fiche().vitesse(), e.info(), a == null ? null : a.fiche(), a == null ? null : a.info(), null);
		}
		return s;
	}

	// ------------------------------------------------------------------ propriétaire

	@Nullable
	public UUID owner() {
		return owner;
	}

	public String ownerName() {
		return ownerName;
	}

	@Nullable
	public UUID syncedOwner() {
		String s = dataTracker.get(OWNER);
		try {
			return s.isEmpty() ? null : UUID.fromString(s);
		} catch (IllegalArgumentException e) {
			return null;
		}
	}

	public boolean isOwner(Entity e) {
		UUID o = getEntityWorld().isClient() ? syncedOwner() : owner;
		return o != null && e != null && o.equals(e.getUuid());
	}

	/** Serveur : son propriétaire, sa fiche et sa place (avant son apparition). */
	void setup(ServerPlayerEntity ownerPlayer, String id, double x, double y, double z, float yaw) {
		owner = ownerPlayer.getUuid();
		ownerName = ownerPlayer.getGameProfile().name();
		dataTracker.set(OWNER, owner.toString());
		dataTracker.set(FICHE, id);
		entryGeneration = -1;
		refreshPositionAndAngles(x, y, z, yaw, 0f);
		lastYaw = yaw;
		dataTracker.set(YAW, yaw);
		MontureFiches.Entry e = entry();
		if (e != null) {
			ensureMotion(e, ConfigManager.server().montures);
			motion.place(x, y, z, yaw);
		}
		setBoundingBox(calculateBoundingBox());
	}

	// ------------------------------------------------------------------ comportement de base

	@Override
	public boolean damage(ServerWorld world, DamageSource source, float amount) {
		// 1.54.8 (R13) : un coup porté par quelqu'un ou quelque chose (pas le feu, la chute...) l'effraie, sans la blesser ;
		// pas celui de son cavalier
		Entity from = source.getSource() != null ? source.getSource() : source.getAttacker();
		Vec3d at = from != null ? new Vec3d(from.getX(), from.getY(), from.getZ()) : source.getPosition();
		if (at != null && from != this && (from == null || from.getVehicle() != this)) {
			vie.coup(world, at.x, at.y, at.z);
		}
		return false; // invulnérable : seuls /kill et le renvoi la font partir
	}

	@Override
	public boolean isAttackable() {
		return false;
	}

	@Override
	public boolean handleAttack(Entity attacker) {
		return true;
	}

	@Override
	public boolean canHit() {
		return !isRemoved();
	}

	@Override
	public boolean canBeHitByProjectile() {
		return false;
	}

	@Override
	public boolean isCollidable(@Nullable Entity entity) {
		return false;
	}

	@Override
	public boolean isPushable() {
		return false;
	}

	@Override
	public boolean isImmuneToExplosion(Explosion explosion) {
		if (getEntityWorld() instanceof ServerWorld sw) {
			vie.explosion(sw, explosion); // 1.51.0 (équipe Z) : un écart à l'explosion
		}
		return true;
	}

	@Override
	public PistonBehavior getPistonBehavior() {
		return PistonBehavior.IGNORE;
	}

	@Override
	public boolean canUsePortals(boolean allowVehicles) {
		return false;
	}

	@Override
	public boolean shouldRender(double distance) {
		MontureSettings s = ConfigManager.server().montures;
		double d = (s == null ? 128 : s.distanceRendu) * Entity.getRenderDistanceMultiplier();
		return distance < d * d;
	}

	@Override
	public ItemStack getPickBlockStack() {
		return Montures.stack(ficheId());
	}

	@Override
	public PositionInterpolator getInterpolator() {
		return interpolator;
	}

	/** La position interpolée sur trois ticks ; le lacet est celui, exact, que le serveur envoie. */
	private static final class YawKeepingInterpolator extends PositionInterpolator {
		private final Entity mount;

		YawKeepingInterpolator(Entity mount) {
			super(mount, 3);
			this.mount = mount;
		}

		@Override
		public void refreshPositionAndAngles(Vec3d pos, float yaw, float pitch) {
			super.refreshPositionAndAngles(pos, mount.getYaw(), pitch);
		}
	}

	// ------------------------------------------------------------------ départ

	@Override
	public void remove(RemovalReason reason) {
		if (!getEntityWorld().isClient() && !isRemoved()) {
			// les passagers descendent à côté tant qu'elle est encore là
			for (Entity p : List.copyOf(getPassengerList())) {
				p.stopRiding();
			}
			if (dismissReason == null) {
				dismissReason = reason == RemovalReason.KILLED ? "kill" : reason.shouldDestroy() ? "supprimee" : "dechargee";
			}
			MontureManager.removed(this, dismissReason);
		}
		super.remove(reason);
	}

	@Override
	public void onRemove(RemovalReason reason) {
		if (!getEntityWorld().isClient()) {
			MontureManager.forget(this);
		}
		super.onRemove(reason);
	}

	// ------------------------------------------------------------------ pose

	public ShipPose pose() {
		return new ShipPose(getX(), getY(), getZ(), getYaw());
	}

	public ShipPose pose(float tickDelta) {
		Vec3d p = getLerpedPos(tickDelta);
		return new ShipPose(p.x, p.y, p.z, getLerpedYaw(tickDelta));
	}

	// ------------------------------------------------------------------ tick

	@Override
	public void tick() {
		float startYaw = getYaw();
		super.tick();
		if (getEntityWorld() instanceof ServerWorld sw) {
			serverTick(sw);
		} else {
			clientTick();
		}
		yawDelta = (float) ShipPose.wrapDegrees(getYaw() - startYaw);
	}

	private void ensureMotion(MontureFiches.Entry e, MontureSettings ms) {
		int g = MontureFiches.generation();
		if (motion != null && motionGeneration == g && motionSettings == ms) {
			return;
		}
		MontureFiches.Entry a = MontureFiches.animal(e.fiche());
		MontureMotion.Params p = MontureMotion.Params.of(e.fiche(), ms.vitesse(e.fiche()), e.info(), a == null ? null : a.fiche(), a == null ? null : a.info(),
				ms);
		if (motion == null) {
			motion = new MontureMotion(p);
			motion.place(getX(), getY(), getZ(), getYaw());
		} else {
			motion.params(p);
		}
		motionGeneration = g;
		motionSettings = ms;
	}

	private void serverTick(ServerWorld world) {
		if (!MontureManager.isActive(this)) {
			// plus la monture active de son propriétaire, ou il est parti : elle ne reste jamais seule (et un double disparaît)
			dismissReason = "orpheline";
			discard();
			return;
		}
		ServerSettings settings = ConfigManager.server();
		MontureSettings ms = settings.montures;
		if (!ms.actives) {
			MontureManager.dismiss(owner, "desactivees");
			return;
		}
		MontureFiches.Entry e = entry();
		if (e == null) {
			dismissReason = "supprimee"; // sa fiche a disparu (un /reload)
			discard();
			return;
		}
		ensureMotion(e, ms);
		MontureMotion m = motion;
		if (Math.abs(m.x - getX()) > 1e-3 || Math.abs(m.y - getY()) > 1e-3 || Math.abs(m.z - getZ()) > 1e-3) {
			m.place(getX(), getY(), getZ(), getYaw()); // déplacée par quelqu'un d'autre (/tp) : elle repart de là, à l'arrêt
		}
		MontureFiche f = e.fiche();
		MontureFiche.Vitesse v = ms.vitesse(f);
		CaravanTerrain terrain = new CaravanTerrain(world, this);
		terrain.tickMemo149();
		// le traîneau : la neige et la glace sous ses patins ; le chariot à voile : le vent du monde
		m.terrainFactor = f.terrain() != null ? sledFactor(world, m, f.terrain()) : 1.0;
		lastTerrainFactor = m.terrainFactor;
		m.terrainFactor *= vie.terrain(terrain, m, ms); // 1.51.0 (équipe Z) : les pentes et les gués
		if (f.propulsion() == MontureFiche.Propulsion.VENT) {
			MontureWind.Wind w = MontureWind.at(world.getTime(), world.getRainGradient(1f), world.getThunderGradient(1f), ms.ventRotationMinutes, ms.ventForce);
			double eff = MontureWind.efficiency(m.yaw, w.yaw());
			m.sailTop = MontureWind.topSpeed(ms.moteurAppoint, v.pas(), v.course(), w.strength(), eff) / 20.0;
			m.sailFill = w.strength() * eff;
		}
		Entity driver = seatEntity[0] >= 0 ? world.getEntityById(seatEntity[0]) : null;
		boolean driven = driver instanceof ServerPlayerEntity sp && sp.getVehicle() == this && isOwner(sp);
		MontureMotion.Input input = MontureMotion.Input.NONE;
		boolean zSprint = false; // 1.51.0 (équipe Z) : Sprint pressé (l'élan), la direction du conducteur
		int zManual = 0;
		if (driven) {
			PlayerInput in = ((ServerPlayerEntity) driver).getPlayerInput();
			double steer = (in.right() ? 1 : 0) - (in.left() ? 1 : 0);
			zManual = (int) steer;
			boolean forwardPress = false, backPress = false;
			if (driver instanceof CaravanInputLatch latch) {
				forwardPress = latch.medievalships$takeForwardPress();
				backPress = latch.medievalships$takeBackPress();
				zSprint = latch.medievalships$takeSprintPress();
			}
			if (gearMode(settings) == CaravanGears.Mode.PALIERS) {
				gears.tick(in.forward(), in.backward(), forwardPress, backPress, m.speed);
				double target = CaravanGears.target(gears.gear(), v.pas() / 20.0, (v.pas() + v.course()) / 40.0, v.course() / 20.0, v.recul() / 20.0);
				input = new MontureMotion.Input(target * m.terrainFactor, 0, steer, true, in.jump());
			} else {
				int throttle = (in.forward() ? 1 : 0) - (in.backward() ? 1 : 0);
				input = new MontureMotion.Input(Double.NaN, throttle, steer, true, in.jump());
			}
		} else {
			gears.reset();
			if (testDriveTicks > 0) {
				// le test en jeu : elle roule seule à la vitesse demandée
				testDriveTicks--;
				input = new MontureMotion.Input(testDriveSpeed, 0, testDriveSteer, true, false);
			}
		}
		// 1.51.0 (équipe Z) : l'élan, la route, la destination ; sans conducteur l'appel et le suivi ; la peur
		ServerPlayerEntity zDriver = driven ? (ServerPlayerEntity) driver : null;
		input = vie.tick(world, terrain, m, ms, f, v, zDriver, input, zManual, zSprint, gears, gearMode(settings) == CaravanGears.Mode.PALIERS,
				!driven && input.driver());
		m.tick(input, terrain);
		if (driven && gearMode(settings) == CaravanGears.Mode.MAINTENIR) {
			gears.follow(m.speed, v.pas() / 20.0, (v.pas() + v.course()) / 40.0, v.course() / 20.0);
		}
		vie.after(world, m, ms, f, zDriver, gears); // 1.51.0 (équipe Z) : le lien, les réactions, ce que les clients voient
		setPosition(m.x, m.y, m.z);
		setYaw(m.yaw);
		dataTracker.set(YAW, m.yaw);
		dataTracker.set(SPEED, (float) m.speed);
		dataTracker.set(TOP, (float) Math.max(0.01, m.params().top * Math.max(0.05, m.terrainFactor)));
		float engine = Math.round(m.engine() * 50) / 50f;
		if (engine != dataTracker.get(ENGINE)) {
			dataTracker.set(ENGINE, engine);
		}
		if (m.impact > 0.05f) {
			dataTracker.set(IMPACT, m.impact);
			dataTracker.set(IMPACT_TIME, world.getTime());
		}
		if (m.blocked) {
			blockedTicks++;
		}
		travelledTotal += Math.abs(m.travelled);
		setBoundingBox(calculateBoundingBox());
	}

	/** Les touches de conduite : le réglage des montures, ou celui des caravanes ({@code "caravanes"}). */
	static CaravanGears.Mode gearMode(ServerSettings s) {
		String m = s.montures.modeConduite;
		return "caravanes".equals(m) ? s.caravanes.gearMode() : CaravanGears.Mode.of(m);
	}

	/** Le facteur du traîneau : ce qu'il y a sous ses points de sol (neige, glace, ailleurs). */
	private static double sledFactor(ServerWorld world, MontureMotion m, MontureFiche.Terrain t) {
		ShipPose pose = m.pose();
		int snow = 0, ice = 0, other = 0;
		BlockPos.Mutable pos = new BlockPos.Mutable();
		for (double[] pr : m.params().probes) {
			double[] w = pose.toWorld(pr[0], 0, pr[1]);
			int kind = surface(world.getBlockState(pos.set(w[0], m.y + 0.05, w[2])));
			if (kind == 0) {
				kind = surface(world.getBlockState(pos.set(w[0], m.y - 0.2, w[2])));
			}
			if (kind == 1) {
				snow++;
			} else if (kind == 2) {
				ice++;
			} else {
				other++;
			}
		}
		return MontureMotion.sledFactor(t, snow, ice, other);
	}

	/** 1 : neige (couche, bloc, poudreuse) ; 2 : glace (glace, compactée, bleue, givrée) ; 0 : autre chose. */
	static int surface(BlockState s) {
		if (s.isOf(Blocks.SNOW) || s.isOf(Blocks.SNOW_BLOCK) || s.isOf(Blocks.POWDER_SNOW)) {
			return 1;
		}
		if (s.isOf(Blocks.ICE) || s.isOf(Blocks.PACKED_ICE) || s.isOf(Blocks.BLUE_ICE) || s.isOf(Blocks.FROSTED_ICE)) {
			return 2;
		}
		return 0;
	}

	private void clientTick() {
		interpolator.tick();
		parseSeats();
		float target = dataTracker.get(YAW);
		if (!clientStarted) {
			clientStarted = true;
			setYaw(target);
			lastYaw = target;
			lastYClient = getY();
		}
		float diff = (float) ShipPose.wrapDegrees(target - getYaw());
		setYaw(Math.abs(diff) > 45 ? target : getYaw() + diff * 0.5f);
		float speed = dataTracker.get(SPEED);
		lastTravelledClient = travelledClient;
		travelledClient += speed;
		accelClient += ((speed - lastSpeedClient) - accelClient) * 0.2;
		lastSpeedClient = speed;
		float turn = -(float) ShipPose.wrapDegrees(getYaw() - lastYaw);
		turnClient += (turn - turnClient) * 0.25f;
		MontureFiche f = fiche();
		double top = Math.max(0.01, dataTracker.get(TOP));
		double ratio = Math.min(1, Math.abs(speed) / top);
		lastPhaseClient = phaseClient;
		lastAnimalPhaseClient = animalPhaseClient;
		if (f != null) {
			gaitTick(f, speed, ratio);
		}
		lastGearClient = gearClient;
		gearClient += 0.8 + 40 * Math.abs(speed) + 6 * dataTracker.get(ENGINE);
		double virage = f == null ? 6 : Math.max(1, f.vitesse().virage());
		steerClient += (MathHelper.clamp(-turnClient / virage, -1, 1) - steerClient) * 0.3;
		double dy = getY() - lastYClient;
		lastYClient = getY();
		airClient += ((Math.abs(dy) > 0.06 && dy > -0.6 ? 1 : 0) - airClient) * 0.3;
		lastBoomClient = boomClient;
		if (f != null && f.propulsion() == MontureFiche.Propulsion.VENT) {
			MontureSettings ms = ConfigManager.server().montures;
			World w = getEntityWorld();
			MontureWind.Wind wind = MontureWind.at(w.getTime(), w.getRainGradient(1f), w.getThunderGradient(1f), ms.ventRotationMinutes, ms.ventForce);
			// 1.54.10 (R16) : la vergue d'une voile carrée (32° au plus), la bôme d'une aurique ; 1.54.12 : empannage retenu
			double boomTarget = MontureRig.sailTarget(f.voile(), MontureWind.relative(getYaw(), wind.yaw()), boomClient);
			if (!boomStarted) {
				// R21 : à son apparition chez ce client, la voile est déjà orientée ; elle partait de 0 et mettait une à deux
				// secondes à s'ouvrir (la vergue d'une voile carrée, de chant de profil pendant ce temps)
				boomStarted = true;
				boomClient = boomTarget;
				lastBoomClient = boomTarget;
			} else {
				boomClient += (boomTarget - boomClient) * 0.06;
			}
		}
		setBoundingBox(calculateBoundingBox());
		Consumer<MontureEntity> fx = clientTicker;
		if (fx != null) {
			fx.accept(this);
		}
	}

	/**
	 * 1.51.0 (allures) : la phase de la monture et celle de son animal attelé avancent du chemin des pieds divisé par leur
	 * foulée (en virage aussi : la bête piétine en tournant sur place) ; le rendu et les bruits de pas lisent les mêmes.
	 */
	private void gaitTick(MontureFiche f, double speed, double ratio) {
		MontureFiches.Entry own = MontureFiches.get(f.id());
		phaseClient += MontureAllure.tickStep(f, own == null ? null : own.info(), gaitEngine, speed, turnClient, ratio, 0);
		MontureFiches.Entry ae = f.animaux() > 0 ? MontureFiches.animal(f) : null;
		if (ae == null) {
			return;
		}
		if (animalPivotGeneration != MontureFiches.generation() && own != null) {
			// les animaux tournent autour du véhicule : le centre du virage est derrière eux (1.54.0, R5 : à leur place moins
			// le pivot du véhicule, son essieu arrière ; jusque-là -z de leur place, toujours 0 puisqu'ils sont devant)
			animalPivotClient = MontureMotion.animalTurnPivot(f, own.info());
			animalPivotGeneration = MontureFiches.generation();
		}
		MontureFiche af = ae.fiche();
		if (chargeGeneration != MontureFiches.generation()) {
			chargeClient = MontureEffort.charge(f, own == null ? null : own.info(), af, ae.info());
			chargeGeneration = own == null ? Integer.MIN_VALUE : MontureFiches.generation();
		}
		// 1.54.0 (R) : l'effort de l'animal attelé (au démarrage, en montée, derrière un lourd ; la retenue au freinage et en
		// descente) ; sa phase avance avec la foulée raccourcie que la pose lit, ses pieds posés ne glissent pas
		double aRatio = MontureAllure.animalRatio(f, af, ratio);
		slopeClient.update(getY(), speed);
		animalEffortClient.tick(0.05, speed, aRatio, accelClient, f.vitesse().acceleration() / 400.0, slopeClient.grade(), chargeClient);
		animalPhaseClient += MontureAllure.tickStep(af, ae.info(), animalGaitEngine, speed, turnClient, aRatio, animalPivotClient,
				animalEffortClient.strideScale());
	}

	/** 1.54.0 (R) : l'effort de l'animal attelé (le rendu le lit ; client). */
	public MontureEffort animalEffort() {
		return animalEffortClient;
	}

	// ------------------------------------------------------------------ lu par le rendu, les sons, les tests

	public double travelled(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastTravelledClient, travelledClient);
	}

	public double gaitPhase(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastPhaseClient, phaseClient);
	}

	/** 1.51.0 : la phase des allures de l'animal attelé (le rendu et ses bruits de pas). */
	public double animalGaitPhase(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastAnimalPhaseClient, animalPhaseClient);
	}

	/** 1.51.0 : la distance (blocs) du centre d'un virage derrière l'animal attelé. */
	public double animalPivot() {
		return animalPivotClient;
	}

	public double gearPhase(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastGearClient, gearClient);
	}

	public double boom(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastBoomClient, boomClient);
	}

	/** Client : la direction (-1..1, positive à droite), lissée. */
	public double steer() {
		return steerClient;
	}

	/** Client : en l'air (0..1, un saut). */
	public double air() {
		return airClient;
	}

	/** Client : la variation de vitesse par tick, lissée. */
	public double acceleration() {
		return accelClient;
	}

	/** La mécanique (0..1). */
	public double engine() {
		return dataTracker.get(ENGINE);
	}

	/** Le virage du client (degrés par tick, positif à droite). */
	public double turnRight() {
		return -turnClient;
	}

	/** Serveur : la vitesse (blocs par tick, signée), le palier, bloquée combien de ticks, distance parcourue, facteur du terrain. */
	public double serverSpeed() {
		return motion == null ? 0 : motion.speed;
	}

	public int gear() {
		return gears.gear();
	}

	public int blockedTicks() {
		return blockedTicks;
	}

	public double travelledTotal() {
		return travelledTotal;
	}

	public double terrainFactor() {
		return lastTerrainFactor;
	}

	@Nullable
	public MontureMotion motion() {
		return motion;
	}

	/** Test : la monture roule à cette vitesse (blocs par tick) pendant ce nombre de ticks, sans conducteur ni frein. */
	public void testDrive(double speed, double steer, int ticks) {
		testDriveTicks = ticks;
		testDriveSpeed = speed;
		testDriveSteer = steer;
	}

	private int testDriveTicks;
	private double testDriveSpeed, testDriveSteer;

	// ------------------------------------------------------------------ boîte

	/** Toutes ses boîtes (la monture et ses animaux) dans une boîte du monde (viser, cacher hors champ). */
	@Override
	protected Box calculateDefaultBoundingBox(Vec3d at) {
		if (dataTracker == null) {
			return super.calculateDefaultBoundingBox(at);
		}
		MontureMotion.Params s = shape();
		if (s == null || s.boxes.isEmpty()) {
			return super.calculateDefaultBoundingBox(at);
		}
		ShipPose p = new ShipPose(at.x, at.y, at.z, getYaw());
		double minX = Double.MAX_VALUE, minY = Double.MAX_VALUE, minZ = Double.MAX_VALUE;
		double maxX = -Double.MAX_VALUE, maxY = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
		for (double[] b : s.boxes) {
			for (int i = 0; i < 4; i++) {
				double[] w = p.toWorld((i & 1) == 0 ? b[0] : b[3], 0, (i & 2) == 0 ? b[2] : b[5]);
				minX = Math.min(minX, w[0]);
				maxX = Math.max(maxX, w[0]);
				minZ = Math.min(minZ, w[2]);
				maxZ = Math.max(maxZ, w[2]);
			}
			minY = Math.min(minY, p.y() + b[1]);
			maxY = Math.max(maxY, p.y() + b[4]);
		}
		return new Box(minX, minY, minZ, maxX, maxY, maxZ);
	}

	// ------------------------------------------------------------------ places et passagers

	/** Le nombre de places (conducteur compris). */
	public int places() {
		MontureFiche f = fiche();
		return f == null ? 1 : Math.max(1, Math.min(seatEntity.length, f.places()));
	}

	/** Une place dans le repère de la monture (x, y, z) : son repère {@code seat_<i>}, sinon derrière le conducteur. */
	public double[] seatLocal(int i) {
		MontureFiches.Entry e = entry();
		if (e == null) {
			return new double[] {0, 1, 0};
		}
		MontureModelInfo info = e.info();
		double[] s = info.seat(i);
		if (s != null) {
			return s;
		}
		double[] s0 = info.seat(0);
		if (s0 == null) {
			s0 = new double[] {0, e.fiche().hauteur() * 0.75, 0};
		}
		return new double[] {i % 2 == 1 ? 0.35 : -0.35, s0[1], s0[2] - 0.7 * ((i + 1) / 2)};
	}

	private boolean[] occupied() {
		boolean[] o = new boolean[places()];
		for (int i = 0; i < o.length; i++) {
			o[i] = seatEntity[i] >= 0;
		}
		return o;
	}

	/** La place d'un passager (-1 : aucune). */
	public int seatOf(Entity passenger) {
		if (getEntityWorld().isClient()) {
			parseSeats();
			return clientSeats.getOrDefault(passenger.getId(), -1);
		}
		for (int i = 0; i < seatEntity.length; i++) {
			if (seatEntity[i] == passenger.getId()) {
				return i;
			}
		}
		return -1;
	}

	/** Serveur : la place que prendrait ce joueur (-1 : pleine) ; seul le propriétaire prend celle du conducteur. */
	int seatForBoarding(PlayerEntity player) {
		return CaravanSeating.seatFor(isOwner(player), occupied());
	}

	@Nullable
	public Entity driver() {
		for (Entity p : getPassengerList()) {
			if (seatOf(p) == 0) {
				return p;
			}
		}
		return null;
	}

	private void syncSeats() {
		StringBuilder sb = new StringBuilder();
		for (int i = 0; i < seatEntity.length; i++) {
			if (seatEntity[i] >= 0) {
				if (sb.length() > 0) {
					sb.append(',');
				}
				sb.append(seatEntity[i]).append(':').append(i);
			}
		}
		dataTracker.set(SEATS, sb.toString());
	}

	private void parseSeats() {
		String s = dataTracker.get(SEATS);
		if (s.equals(parsedSeats)) {
			return;
		}
		parsedSeats = s;
		clientSeats.clear();
		if (s.isEmpty()) {
			return;
		}
		for (String part : s.split(",")) {
			String[] kv = part.split(":");
			try {
				int id = Integer.parseInt(kv[0]), seat = Integer.parseInt(kv[1]);
				clientSeats.put(id, seat);
				lastSeat.put(id, seat);
			} catch (RuntimeException ignored) {
				// entrée mal formée : ignorée
			}
		}
	}

	@Override
	protected boolean canAddPassenger(Entity passenger) {
		// une place libre pour lui : celle du conducteur au seul propriétaire ; un être vivant posé par commande ou par l'API
		// (un villageois, comme dans les caravanes) prend une place passager
		if (getPassengerList().size() >= places() || dismissReason != null || !(passenger instanceof LivingEntity)) {
			return false;
		}
		if (getEntityWorld().isClient()) {
			return true;
		}
		return CaravanSeating.seatFor(passenger instanceof PlayerEntity && isOwner(passenger), occupied()) >= 0;
	}

	@Override
	protected void addPassenger(Entity passenger) {
		super.addPassenger(passenger);
		if (getEntityWorld().isClient()) {
			return;
		}
		if (passenger instanceof CaravanInputLatch latch) {
			// les pressions faites à pied avant de monter ne la font pas partir
			latch.medievalships$takeForwardPress();
			latch.medievalships$takeBackPress();
			latch.medievalships$takeSprintPress();
		}
		int seat = pendingSeat;
		boolean ownerP = passenger instanceof PlayerEntity && isOwner(passenger);
		if (seat < 0 || seat >= places() || seatEntity[seat] >= 0 || (seat == 0 && !ownerP)) {
			seat = CaravanSeating.seatFor(ownerP, occupied());
		}
		if (seat >= 0) {
			seatEntity[seat] = passenger.getId();
			lastSeat.put(passenger.getId(), seat);
			syncSeats();
			passenger.setYaw(getYaw());
			passenger.setHeadYaw(getYaw());
			if (passenger instanceof LivingEntity living) {
				living.setBodyYaw(getYaw());
			}
		}
	}

	@Override
	protected void removePassenger(Entity passenger) {
		super.removePassenger(passenger);
		if (getEntityWorld().isClient()) {
			return;
		}
		boolean changed = false;
		for (int i = 0; i < seatEntity.length; i++) {
			if (seatEntity[i] == passenger.getId()) {
				seatEntity[i] = -1;
				lastSeat.put(passenger.getId(), i);
				changed = true;
			}
		}
		if (changed) {
			syncSeats();
		}
	}

	private int seatIndex(Entity passenger) {
		int s = seatOf(passenger);
		return s >= 0 ? s : lastSeat.getOrDefault(passenger.getId(), 0);
	}

	@Override
	@Nullable
	public LivingEntity getControllingPassenger() {
		return null; // le mouvement est celui du serveur ; le conducteur n'envoie que ses touches
	}

	@Override
	protected Vec3d getPassengerAttachmentPos(Entity passenger, EntityDimensions dimensions, float scaleFactor) {
		double[] s = seatLocal(seatIndex(passenger));
		double sx = s[0], sy = s[1], sz = s[2];
		double[] tp = terrainPose;
		if (tp != null && age - terrainPoseAge <= 2 && getEntityWorld().isClient()) {
			// 1.52.0 (allures) : la selle penchée et levée avec le corps posé sur le sol (le client seul le dessine)
			double[] sh = new double[3];
			MontureAllure.terrainShift(tp, sx, sy, sz, sh);
			sx += sh[0];
			sy += sh[1];
			sz += sh[2];
		}
		double[] d = pose().dirToWorld(sx, sy, sz);
		return new Vec3d(d[0], d[1], d[2]);
	}

	@Override
	protected void updatePassengerPosition(Entity passenger, PositionUpdater positionUpdater) {
		super.updatePassengerPosition(passenger, positionUpdater);
		if (yawDelta != 0) {
			passenger.setYaw(passenger.getYaw() + yawDelta);
			passenger.setHeadYaw(passenger.getHeadYaw() + yawDelta);
		}
		clampPassengerYaw(passenger);
	}

	@Override
	public void onPassengerLookAround(Entity passenger) {
		clampPassengerYaw(passenger);
	}

	/** Le corps face à l'avant ; la tête tourne de 105 degrés au plus (comme en caravane). */
	private void clampPassengerYaw(Entity passenger) {
		float facing = getYaw();
		if (passenger instanceof LivingEntity living) {
			living.setBodyYaw(facing);
		}
		float f = (float) ShipPose.wrapDegrees(passenger.getYaw() - facing);
		float g = MathHelper.clamp(f, -105f, 105f);
		if (g != f) {
			passenger.lastYaw += g - f;
			passenger.setYaw(passenger.getYaw() + g - f);
			passenger.setHeadYaw(passenger.getYaw());
		}
	}

	/** Descendre : à côté de sa place, jamais dans la monture ni sur elle ; sinon devant, derrière, de l'autre côté. */
	@Override
	public Vec3d updatePassengerForDismount(LivingEntity passenger) {
		MontureMotion.Params sh = shape();
		if (sh == null || sh.boxes.isEmpty()) {
			return super.updatePassengerForDismount(passenger);
		}
		double[] b = sh.boxes.get(0);
		double[] seat = seatLocal(Math.max(0, seatIndex(passenger)));
		double z = Math.max(b[2] + 0.3, Math.min(b[5] - 0.3, seat[2]));
		double mid = (b[2] + b[5]) / 2, rear = b[2] + 0.3;
		// 1.50.4 : le côté se prend au bord de toutes les boîtes à cette hauteur (les chevaux attelés en paire débordent la caisse)
		double sideL = sideAt(sh, z, true), sideR = sideAt(sh, z, false);
		double[][] spots = {{seat[0] < -0.1 ? sideR : sideL, z}, {seat[0] < -0.1 ? sideL : sideR, z}, {sideAt(sh, mid, true), mid},
				{sideAt(sh, mid, false), mid}, {0, b[2] - 0.8}, {sideAt(sh, rear, true), rear}, {sideAt(sh, rear, false), rear}};
		ShipPose p = pose();
		World world = getEntityWorld();
		for (double[] s : spots) {
			double[] w = p.toWorld(s[0], 0, s[1]);
			Vec3d spot = Seats.standingSpot(world, passenger, w[0], getY() + 1.6, w[2], getYaw(), getY());
			if (spot != null && Math.abs(spot.y - getY()) < 2.5 && !inside(sh, p, spot)) {
				return spot;
			}
		}
		return super.updatePassengerForDismount(passenger);
	}

	/** Le bord gauche (+x) ou droit (-x) de toutes ses boîtes qui couvrent cette hauteur z (en long), plus 0,6 bloc. */
	private static double sideAt(MontureMotion.Params sh, double z, boolean left) {
		double[] b0 = sh.boxes.get(0);
		double edge = left ? b0[3] : b0[0];
		for (double[] b : sh.boxes) {
			if (z > b[2] - 0.5 && z < b[5] + 0.5) {
				edge = left ? Math.max(edge, b[3]) : Math.min(edge, b[0]);
			}
		}
		return left ? edge + 0.6 : edge - 0.6;
	}

	/** Ce point est-il dans une de ses boîtes, ou à moins d'une demi-largeur de joueur (au sol, jusqu'en haut) ? */
	private static boolean inside(MontureMotion.Params sh, ShipPose p, Vec3d at) {
		double[] l = p.toLocal(at.x, at.y, at.z);
		for (double[] b : sh.boxes) {
			if (l[0] > b[0] - 0.3 && l[0] < b[3] + 0.3 && l[2] > b[2] - 0.3 && l[2] < b[5] + 0.3 && l[1] < b[4]) {
				return true;
			}
		}
		return false;
	}

	/** Serveur : un joueur prend une place (vrai : assis). */
	boolean board(ServerPlayerEntity player, int seat) {
		pendingSeat = seat;
		try {
			return player.startRiding(this);
		} finally {
			pendingSeat = -1;
		}
	}

	@Override
	public ActionResult interact(PlayerEntity player, Hand hand) {
		if (player.getVehicle() == this) {
			return ActionResult.PASS;
		}
		if (!getEntityWorld().isClient() && player instanceof ServerPlayerEntity zp) {
			ActionResult care = vie.interact(zp, hand); // 1.51.0 (équipe Z) : une caresse, un repas, un nom (null : monter, comme avant)
			if (care != null) {
				return care;
			}
		}
		if (player.isSneaking() || player.getStackInHand(hand).getItem() instanceof MontureItem) {
			return ActionResult.PASS;
		}
		if (getEntityWorld().isClient()) {
			return ActionResult.SUCCESS;
		}
		if (!(player instanceof ServerPlayerEntity sp)) {
			return ActionResult.PASS;
		}
		if (sp.hasVehicle()) {
			sp.sendMessage(Text.literal("Descendez d'abord de votre monture ou de votre siège.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		if (!MontureManager.mayBoard(this, sp)) {
			sp.sendMessage(Text.literal("Vous n'êtes pas autorisé à monter sur la monture de " + ownerName + ".").formatted(Formatting.RED), true);
			return ActionResult.FAIL;
		}
		int seat = seatForBoarding(sp);
		if (seat < 0) {
			sp.sendMessage(Text.literal(isOwner(sp) || places() > 1 ? "La monture est pleine." : "Cette monture n'a qu'une place, celle de son propriétaire.")
					.formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		if (!board(sp, seat)) {
			return ActionResult.PASS;
		}
		MontureManager.mounted(this, sp, seatOf(sp));
		return ActionResult.SUCCESS;
	}

	// ------------------------------------------------------------------ PilotedVehicle

	@Override
	public VehicleDimensions vehicleDimensions() {
		MontureMotion.Params s = shape();
		if (s == null || s.boxes.isEmpty()) {
			return new VehicleDimensions(2, 1, 2);
		}
		double x1 = Double.MAX_VALUE, x2 = -Double.MAX_VALUE, z1 = Double.MAX_VALUE, z2 = -Double.MAX_VALUE, h = 0;
		for (double[] b : s.boxes) {
			x1 = Math.min(x1, b[0]);
			x2 = Math.max(x2, b[3]);
			z1 = Math.min(z1, b[2]);
			z2 = Math.max(z2, b[5]);
			h = Math.max(h, b[4]);
		}
		return new VehicleDimensions(z2 - z1, x2 - x1, h);
	}

	/** Le point que vise la caméra : au centre de la monture, à hauteur des épaules du conducteur. */
	private double[] focusLocal() {
		MontureMotion.Params s = shape();
		double cz = 0, h = 1.5;
		if (s != null && !s.boxes.isEmpty()) {
			double[] b = s.boxes.get(0);
			cz = (b[2] + b[5]) / 2;
			h = b[4];
		}
		double[] seat = seatLocal(0);
		return new double[] {0, Math.max(seat[1] + 1.2, h * 0.6), cz};
	}

	@Override
	public Vec3d cameraFocus(float tickDelta) {
		double[] f = focusLocal();
		return localToWorld(new Vec3d(f[0], f[1], f[2]), tickDelta);
	}

	/**
	 * La caméra derrière et un peu au-dessus, à la distance et à la hauteur de la fiche (fois les réglages
	 * {@code montures.cameraDistance} et {@code cameraHauteur}), jamais dans la monture.
	 */
	@Override
	@Nullable
	public VehicleFraming.Framing cameraFraming(double fovDeg, double aspect, double distanceScale, double heightScale) {
		MontureFiche f = fiche();
		if (f == null) {
			return null;
		}
		MontureSettings ms = ConfigManager.server().montures;
		MontureMotion.Params s = shape();
		double half = s == null || s.boxes.isEmpty() ? 1 : (s.boxes.get(0)[5] - s.boxes.get(0)[2]) / 2;
		double d = Math.max(f.camera().distance() * ms.cameraDistance, half + 2.0);
		double h = Math.max(0.3, f.camera().hauteur() * ms.cameraHauteur);
		return VehicleFraming.fromRadius(Math.hypot(d, h), Math.toDegrees(Math.atan2(h, d)), distanceScale, heightScale);
	}

	/** 1.50.0 (équipe F) : chaque fiche son cadrage (toutes les montures ont le même type d'entité). */
	@Override
	public Object cameraKind() {
		MontureFiche f = fiche();
		MontureSettings ms = ConfigManager.server().montures;
		if (cameraKey == null || cameraKeyFiche != f || cameraKeySettings != ms) {
			cameraKeyFiche = f;
			cameraKeySettings = ms;
			cameraKey = new Object();
		}
		return cameraKey;
	}

	@Override
	public float headingYaw(float tickDelta) {
		return getLerpedYaw(tickDelta);
	}

	@Override
	public boolean isDriver(Entity entity) {
		return entity != null && entity.getVehicle() == this && seatOf(entity) == 0 && isOwner(entity);
	}

	@Override
	public double forwardSpeed() {
		return dataTracker.get(SPEED);
	}

	@Override
	public double topSpeed() {
		return Math.max(0.01, dataTracker.get(TOP));
	}

	@Override
	public float turnRate() {
		return turnClient;
	}

	/** Le profil de sons de véhicule ({@code vehicles/sounds/monture_*.json}) selon ce qu'elle est. */
	@Override
	@Nullable
	public String soundProfile() {
		MontureFiche f = fiche();
		if (f == null) {
			return null;
		}
		return switch (f.sorte()) {
			case ANIMAL -> "monture_animal";
			case ATTELE -> f.allure() == MontureFiche.Allure.PATINS ? "monture_traineau" : "monture_attele";
			case AUTONOME -> switch (f.propulsion()) {
				case VAPEUR -> "monture_vapeur";
				case VENT -> "monture_vent";
				default -> "monture_moteur";
			};
		};
	}

	@Override
	@Nullable
	public Vec3d soundAnchor(String name) {
		MontureMotion.Params s = shape();
		double cz = 0, h = 1.5;
		if (s != null && !s.boxes.isEmpty()) {
			double[] b = s.boxes.get(0);
			cz = (b[2] + b[5]) / 2;
			h = b[4];
		}
		if (name == null) {
			return null;
		}
		return switch (name) {
			case "axle", "wheels", "wheels_front", "wheels_rear", "hooves", "skids" -> new Vec3d(0, 0.2, cz);
			case "engine", "boiler", "chimney" -> {
				MontureFiches.Entry e = entry();
				if (e != null && !e.info().smokes().isEmpty()) {
					double[] sm = e.info().smokes().get(0);
					yield new Vec3d(sm[0], sm[1] - 0.3, sm[2]);
				}
				yield new Vec3d(0, h * 0.6, cz);
			}
			case "horse", "animals" -> {
				MontureFiche f = fiche();
				MontureFiches.Entry e = entry();
				if (f != null && e != null && f.animaux() > 0) {
					double[] p = MontureMotion.animalPositions(f, e.info()).get(0);
					yield new Vec3d(0, p[1] + 1.2, p[2]);
				}
				yield new Vec3d(0, h * 0.6, cz);
			}
			default -> new Vec3d(0, h * 0.5, cz);
		};
	}

	@Override
	public Vec3d localToWorld(Vec3d local, float tickDelta) {
		double[] w = pose(tickDelta).toWorld(local.x, local.y, local.z);
		return new Vec3d(w[0], w[1], w[2]);
	}

	@Override
	public float[] lastImpact() {
		long t = dataTracker.get(IMPACT_TIME);
		return t < 0 ? new float[] {0f, -1f} : new float[] {dataTracker.get(IMPACT), (float) t};
	}

	@Override
	public boolean onLand() {
		return true;
	}

	// ------------------------------------------------------------------ 1.51.0 (équipe Z) : le principe « Zelda »

	/** Serveur : le principe « Zelda » de cette monture (le sifflet, l'élan, le lien, la peur, la destination). */
	public MontureVie vie() {
		return vie;
	}

	/** Serveur : ce que les clients voient du principe « Zelda » (chaque valeur n'est envoyée que si elle change). */
	void zSync(int cue, long cueTime, int etat, float lien, String dest) {
		dataTracker.set(Z_CUE, cue);
		dataTracker.set(Z_CUE_TIME, cueTime);
		dataTracker.set(Z_ETAT, etat);
		dataTracker.set(Z_LIEN, lien);
		dataTracker.set(Z_DEST, dest == null ? "" : dest);
	}

	/** La dernière réaction ({@code MontureSignal.cue} : son genre et où elle regarde). */
	public int zCue() {
		return dataTracker.get(Z_CUE);
	}

	/** L'instant de la dernière réaction (ticks du monde ; -1 : aucune). */
	public long zCueTime() {
		return dataTracker.get(Z_CUE_TIME);
	}

	/** L'état de conduite empaqueté ({@code MontureSignal.etat} : les crans d'élan, la route, l'allure...). */
	public int zEtat() {
		return dataTracker.get(Z_ETAT);
	}

	/** Le niveau du lien (cœurs pleins plus la part du suivant, 0..5 ; -1 : une monture qui ne s'attache pas). */
	public float zLien() {
		return dataTracker.get(Z_LIEN);
	}

	/** La destination ("x z" ; "" : aucune). */
	public String zDest() {
		return dataTracker.get(Z_DEST);
	}
}
