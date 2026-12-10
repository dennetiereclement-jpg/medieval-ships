package fr.medievalships.core.caravan;

/**
 * The caravans' settings (1.42.0), {@code "server": {"caravanes": {...}}} of {@code config/medievalships.json}. The
 * movement values are the server's; the drawing and effect distances are read by each client from its own file, like the
 * other decorations' ({@code necro}, {@code bataille}...). Who may board is {@code "server": {"caravanPassengers": ...}}
 * ({@link CaravanSeating.Mode}).
 */
public final class CaravanSettings {
	public static final double DEFAULT_MAX_SPEED = 0.26, DEFAULT_REVERSE_SPEED = 0.06;
	public static final double DEFAULT_SLOW_SPEED = 0.09, DEFAULT_MEDIUM_SPEED = 0.17;

	/** Top speed at a gallop (blocks per tick: 0.26 = 5.2 blocks per second), 0.05-0.6. */
	public double maxSpeed = DEFAULT_MAX_SPEED;
	/** Top speed backing up (blocks per tick), 0.01-0.2. */
	public double reverseSpeed = DEFAULT_REVERSE_SPEED;
	/** Multiplies the acceleration and the braking (1 = the weight of a loaded wagon), 0.2-4. */
	public double acceleration = 1.0;
	/**
	 * How the driver's keys set the speed: {@code "paliers"} (default: a press on Forward goes up a step, slow / medium /
	 * fast, a press on Back goes down one, Back held at a standstill backs up) or {@code "maintenir"} (Forward held
	 * accelerates, Back held brakes: the former behaviour). See {@link CaravanGears}.
	 */
	public String gearMode = CaravanGears.Mode.PALIERS.id;
	/** The slow step's speed (a walk, blocks per tick), 0.02 up to {@link #maxSpeed}; the fast step is {@link #maxSpeed}. */
	public double slowSpeed = DEFAULT_SLOW_SPEED;
	/** The medium step's speed (a trot), between the slow one and {@link #maxSpeed}. */
	public double mediumSpeed = DEFAULT_MEDIUM_SPEED;
	/** Client: the caravan and its horse are drawn within this distance (blocks), 16-512... */
	public double renderDistance = 128.0;
	/** ...the horse's animations and the wheels' turning within this one (beyond, a still team), 0-256... */
	public double animationDistance = 64.0;
	/** ...the small moving details (lanterns, fabrics, gears, the armour's details) within this one, 0-256... */
	public double detailDistance = 40.0;
	/** ...and the particles (smoke, steam, magic, embers) within this one, 0-128. */
	public double effectsDistance = 32.0;
	/**
	 * May every player use {@code /caravane autoriser|retirer} for his own caravan? False (default): admins only, like the
	 * other commands (the players are let in by team, by the API or by an admin's list).
	 */
	public boolean playersMayAuthorize = false;
	/** Client: the themed particles at all. */
	public boolean particles = true;
	/** Client: multiplies the particles' rate, 0-2. */
	public double particleChance = 1.0;
	/** Client: the reins drawn from the driver's hands to the horse's bit. */
	public boolean reins = true;
	/**
	 * Client: use the horse of the external horse mod when it is installed ({@code chevaux.json}, {@code "externe"}); false
	 * always draws the mod's own horse ({@code "secours"}).
	 */
	public boolean externalHorse = true;
	/** Client: the driver's words in a bubble above his head when he changes step. */
	public boolean speechBubbles = true;
	/** Client: the three horseshoes of the steps beside the hotbar, for the driver. */
	public boolean gearHud = true;
	/** Client: the vanilla and mods' blocks and items of the descriptors ({@code "attachments"}: lanterns, crates...). */
	public boolean attachments = true;
	/** Client: the soft halo of light around the lanterns' flames, and their flicker. */
	public boolean lanternHalos = true;
	/** Client: dust, gravel and splashes from the ground under the wheels and the hooves at the medium and fast steps. */
	public boolean gaitParticles = true;
	/**
	 * 1.43.0: each owner's travelling trunk, shared by his caravans and saved with the world (Shift + right click on the
	 * caravan, or the inventory key seated in it). False: it cannot be opened (its contents stay saved).
	 */
	public boolean trunk = true;
	/** 1.43.0: rows of nine slots of the trunk, 1-6 (a trunk holding more shows as many rows as it needs). */
	public int trunkRows = 3;
	/** 1.43.0: the rear door opens by itself when the caravan is stopped and its owner stands near its rear. */
	public boolean autoDoor = true;
	/** 1.43.0: multiplies the step's speed on the tag {@code medievalships:caravan_routes} (paths, cobbles, planks...), 0.5-2. */
	public double roadSpeed = CaravanRoads.DEFAULT_ROAD;
	/** 1.43.0: multiplies it on the tag {@code medievalships:caravan_lent} (sand, deep snow, mud...), 0.2-1.5. */
	public double roughSpeed = CaravanRoads.DEFAULT_ROUGH;
	/** Client (1.43.0): the road or slow-ground sign beside the steps' horseshoes. */
	public boolean terrainHud = true;
	// ---- 1.44.0: solid, the camera with the mouse, the sway
	/**
	 * 1.44.0: the caravans are solid (their body's boxes and their horse): one walks against them, stands on their roof, a
	 * moving team shoves aside who is in its way. Read by the server (the mobs) and by each client (its player).
	 */
	public boolean solid = true;
	/** Client (1.44.0): multiplies the body's roll, pitch and bounce at each gait (1 = as in 1.43.0), 0-3. */
	public double swayScale = DEFAULT_SWAY;
	/**
	 * Client (1.44.0): seconds without moving the mouse, while the team rolls, after which the pilot camera turned with the
	 * mouse swings back behind the caravan (0: never), 0-60.
	 */
	public double cameraRecenterSeconds = DEFAULT_RECENTER;
	public static final double DEFAULT_SWAY = 1.8, DEFAULT_RECENTER = 4.0;

	// ---- 1.44.0: driving (the roads followed, the spurs)
	/**
	 * 1.44.0: on a road, while the driver touches neither left nor right, the horse follows it by itself
	 * ({@link CaravanRoadFollow}).
	 */
	public boolean followRoads = true;
	/** 1.44.0: the spurs at the gallop (the Sprint key, {@link CaravanSpurs}), 0-8 (0: none). */
	public int spurs = CaravanSpurs.DEFAULT_SPURS;
	/** 1.44.0: a touch of the spurs adds this share of the speed (0.35 = +35 %), 0.05-1. */
	public double spurBoost = CaravanSpurs.DEFAULT_BOOST;
	/** 1.44.0: how long a burst lasts (seconds), 0.5-10. */
	public double spurSeconds = CaravanSpurs.DEFAULT_SECONDS;
	/** 1.44.0: how long one spur takes to come back (seconds), 1-60. */
	public double spurRecharge = CaravanSpurs.DEFAULT_RECHARGE;

	// ---- 1.44.0: the whistle, the rain (team Z2)
	/** 1.44.0: the key "Appeler ma caravane" makes the owner's caravan come to him (false: he only whistles). */
	public boolean whistle = true;
	/** 1.44.0: the farthest his caravan hears the whistle (blocks, from its horse), 8-128. */
	public double whistleRange = CaravanCall.DEFAULT_RANGE;
	/** Client (1.44.0): the rain drumming on the canvas, heard by a passenger inside. */
	public boolean rainCanvas = true;
	/** Client (1.44.0): drops dripping off the eaves when it rains (particles, within {@link #effectsDistance}). */
	public boolean roofDrips = true;
	/** 1.44.0: on a trip, now and then, the driver whistles a tune ({@link CaravanChatter}). */
	public boolean driverWhistles = true;
	/** 1.44.0: on a trip, now and then, the driver talks to his horse (a bubble, the horse sometimes answering). */
	public boolean driverTalks = true;
	/** 1.44.0: the time between two of the driver's tunes or words on a trip (seconds, drawn between the two), 10-900. */
	public double chatterMinSeconds = CaravanChatter.DEFAULT_MIN_SECONDS, chatterMaxSeconds = CaravanChatter.DEFAULT_MAX_SECONDS;

	// ---- 1.45.0: what drawing them costs
	/**
	 * Client (1.45.0): beyond this distance (blocks) a caravan is drawn with its level of detail
	 * ({@code caravane_<id>_lod.bbmodel}, when the model has one) and without its small attachments; 0: never, 0-256.
	 */
	public double lodDistance = DEFAULT_LOD_DISTANCE;
	/**
	 * Client (1.45.0): the inside of the body (the model's group {@code interieur}, the attachments {@code "interior": true})
	 * is not drawn while its door is closed and the camera outside it.
	 */
	public boolean interiorCulling = true;
	public static final double DEFAULT_LOD_DISTANCE = 28.0;

	// ---- 1.46.0: life aboard and the weather (team C)
	/** 1.46.0: the driver's words in context (the rain, dusk, a new country, a village, a kilometre... {@link CaravanChatter.Situation}). */
	public boolean situationTalk = true;
	/**
	 * 1.46.0: the outside lanterns are out by day and lit at dusk (or in the dark), the inside one while somebody sits inside
	 * at night ({@link CaravanLanterns}); false: always lit, as in 1.45.0.
	 */
	public boolean lanternsAuto = true;
	/** Client (1.46.0): the snow piling up on the roof and the luggage ({@link CaravanRoofSnow}). */
	public boolean roofSnow = true;
	/** Client (1.46.0): the body darker and glossy under the rain, drying afterwards. */
	public boolean wetLook = true;
	/** Client (1.46.0): mud on the wheels and the bottom of the body after muddy ground, washed by water and rain. */
	public boolean mud = true;
	/** Client (1.46.0): the hand to the mouth of a player whistling for his caravan, of the driver whistling a tune or lighting the lanterns. */
	public boolean handGestures = true;
	// ---- 1.46.0: the companion horse (team A, {@link HorseBond}, {@link HorseCare}, {@link HorseFear})
	/** 1.46.0: the bond's points per block driven together (the owner on the driver's bench), 0-1. */
	public double bondPerBlock = HorseBond.DEFAULT_PER_BLOCK;
	/** 1.46.0: the bond's points per stroke on the neck (the key "Flatter le cheval"), 0-50. */
	public double bondPerPet = HorseBond.DEFAULT_PER_PET;
	/** 1.46.0: the bond's points per simple meal (an apple, a carrot; a golden one gives more), 0-100. */
	public double bondPerMeal = HorseBond.DEFAULT_PER_MEAL;
	/** 1.46.0: the points each of the five hearts needs (cumulative, increasing). */
	public double[] bondHearts = HorseBond.DEFAULT_HEARTS.clone();
	/** 1.46.0: the time between two strokes and between two meals (seconds), 0-600. */
	public double petCooldownSeconds = HorseCare.DEFAULT_PET_COOLDOWN, mealCooldownSeconds = HorseCare.DEFAULT_MEAL_COOLDOWN;
	/** 1.46.0: the bond's bonuses: the whistle's extra range from 2 hearts (blocks, 0-64), the extra spurs from 3 (0-4). */
	public double bondWhistleBonus = HorseBond.DEFAULT_WHISTLE_BONUS;
	public int bondSpurBonus = HorseBond.DEFAULT_SPUR_BONUS;
	/** 1.46.0: the share of a spur's recharge time saved from 4 hearts (0.2 = 20 %), 0-0.8. */
	public double bondRechargeCut = HorseBond.DEFAULT_RECHARGE_CUT;
	/** 1.46.0: from 5 hearts, the horse greets its owner coming near (a neigh, its head turned to him). */
	public boolean bondGreeting = true;
	/** 1.46.0: the horse is scared by monsters at night and shies at explosions nearby ({@link HorseFear}). */
	public boolean horseFear = true;
	/** 1.46.0: how near a monster or an explosion scares it (blocks), 2-32. */
	public double fearRange = HorseFear.DEFAULT_RANGE;
	/** Client (1.46.0): the bond's hearts next to the spurs in the driver's HUD. */
	public boolean bondHud = true;
	// ---- 1.46.0 (the ground): slopes, fords, ruts, arrows
	/** 1.46.0: a marked climb or descent slows the team down (the horse pulls, the driver brakes) ({@link CaravanSlope}). */
	public boolean slopes = true;
	/** 1.46.0: how much a steep slope slows the team down, 0-0.6 (0.4: 60 % of the speed). */
	public double slopeSlowdown = CaravanSlope.DEFAULT_SLOWDOWN;
	/** 1.46.0: shallow water (one block) is crossed more slowly, with splashes ({@link CaravanFord}); false: as 1.45. */
	public boolean fords = true;
	/** 1.46.0: the speed factor in a ford, every wheel and both hooves in the water, 0.2-1. */
	public double fordSpeed = CaravanFord.DEFAULT_SPEED;
	/** Client (1.46.0): the wheels and the hooves leave tracks on soft ground ({@link CaravanTracks}). */
	public boolean wheelTracks = true;
	/** Client (1.46.0): how long the tracks last (seconds), 5-300. */
	public double wheelTrackSeconds = CaravanTracks.DEFAULT_SECONDS;
	/** 1.46.0: arrows and bolts stick in the body (else they fall at its foot); the projectiles never go through it. */
	public boolean arrowsStick = true;

	// ---- 1.47.0 (team A): the horse knows the way
	/** 1.47.0: with a destination, the horse steers by itself while the driver does not ({@link CaravanRouteAssist}). */
	public boolean routeAssist = true;
	/** Client (1.47.0): the compass strip at the top of the driver's screen (the destination's direction and distance). */
	public boolean routeHud = true;
	/** 1.47.0: two whistles (within 1.5 s) of the owner on foot: his caravan follows him ({@link CaravanFollow}). */
	public boolean followMe = true;
	/** 1.47.0: seconds without steering before the horse leads, 0.25-10. */
	public double routeIdleSeconds = 1.0;
	/** 1.47.0: within this many blocks of the destination it walks (6-64), within that many it stops (2-32, under the first). */
	public double routeSlowDistance = CaravanRouteAssist.DEFAULT_SLOW, routeArriveDistance = CaravanRouteAssist.DEFAULT_ARRIVE;
	/** 1.47.0: seconds blocked before the horse gives the reins back ("Le chemin est barré"), 1-60. */
	public double routeBlockedSeconds = 5.0;
	/** 1.47.0: the following stops this near its owner (2-16 blocks) and sets off beyond that far (near + 1 to 32). */
	public double followNear = CaravanFollow.DEFAULT_NEAR, followFar = CaravanFollow.DEFAULT_FAR;
	/** 1.47.0: the owner farther than this ends the following (16-128 blocks). */
	public double followLost = CaravanFollow.DEFAULT_LOST;
	/** 1.47.0: seconds blocked before the following gives up, 2-60. */
	public double followBlockedSeconds = 10.0;

	/** 1.47.0 (team A): clamps the values of the destination's and the following's block. */
	private void sanitizeRoute147() {
		routeIdleSeconds = clamp(routeIdleSeconds, 0.25, 10, 1.0);
		routeSlowDistance = clamp(routeSlowDistance, 6, 64, CaravanRouteAssist.DEFAULT_SLOW);
		routeArriveDistance = clamp(routeArriveDistance, 2, Math.min(32, routeSlowDistance - 1), Math.min(CaravanRouteAssist.DEFAULT_ARRIVE, routeSlowDistance - 1));
		routeBlockedSeconds = clamp(routeBlockedSeconds, 1, 60, 5.0);
		followNear = clamp(followNear, 2, 16, CaravanFollow.DEFAULT_NEAR);
		followFar = clamp(followFar, followNear + 1, 32, Math.max(followNear + 1, CaravanFollow.DEFAULT_FAR));
		followLost = clamp(followLost, Math.max(16, followFar + 8), 128, Math.max(CaravanFollow.DEFAULT_LOST, followFar + 8));
		followBlockedSeconds = clamp(followBlockedSeconds, 2, 60, 10.0);
	}

	/** 1.47.0 (team A): the assistance's settings in ticks and blocks. */
	public CaravanRouteAssist.Params routeParams() {
		return new CaravanRouteAssist.Params(routeSlowDistance, routeArriveDistance, (int) Math.round(routeIdleSeconds * 20),
				(int) Math.round(routeBlockedSeconds * 20));
	}

	/** 1.47.0 (team A): the following's settings in blocks and ticks. */
	public CaravanFollow.Params followParams() {
		return new CaravanFollow.Params(followNear, followFar, followLost, (int) Math.round(followBlockedSeconds * 20));
	}

	// ---- 1.47.0: beasts, passengers and villages (team B, {@link CaravanCargoRules})
	/** 1.47.0: beasts held on a leash can be tied behind the caravan (a lead in hand, a right click on it). */
	public boolean leashBeasts = true;
	/** 1.47.0: the beasts tied behind at once, 0-8 (0: none). */
	public int maxLeashed = CaravanCargoRules.DEFAULT_MAX_LEASHED;
	/** 1.47.0: the fastest step with beasts tied behind: 1 the walk, 2 the trot (default), 3 the gallop (no limit). */
	public int leashedMaxTier = CaravanCargoRules.DEFAULT_TIER;
	/** 1.47.0: villagers and small animals ride inside (seats 1 to 4), the players always first. */
	public boolean mobPassengers = true;
	/** 1.47.0: farther than this from its owner (blocks, 16-128), a caravan sets its creatures down beside it. */
	public double passengersStayRange = CaravanCargoRules.DEFAULT_STAY_RANGE;
	/** 1.47.0: the villagers turn their heads to a caravan rolling through their village, children run beside it, a golem offers a flower. */
	public boolean villageLife = true;
	/** Client (1.47.0): the beasts tied behind and the step they allow, next to the horseshoes of the driver's HUD. */
	public boolean cargoHud = true;

	/** 1.47.0 (team B): clamps the values of the beasts' block. */
	private void sanitizeCargo147() {
		maxLeashed = Math.max(0, Math.min(CaravanCargoRules.MAX_LEASHED, maxLeashed));
		leashedMaxTier = CaravanCargoRules.capTier(leashedMaxTier);
		passengersStayRange = clamp(passengersStayRange, CaravanCargoRules.MIN_STAY_RANGE, CaravanCargoRules.MAX_STAY_RANGE,
				CaravanCargoRules.DEFAULT_STAY_RANGE);
	}

	/** 1.46.0: clamps the values of the ground's block. */
	private void sanitizeGround146() {
		slopeSlowdown = clamp(slopeSlowdown, 0, CaravanSlope.MAX_SLOWDOWN, CaravanSlope.DEFAULT_SLOWDOWN);
		fordSpeed = clamp(fordSpeed, 0.2, 1.0, CaravanFord.DEFAULT_SPEED);
		wheelTrackSeconds = clamp(wheelTrackSeconds, 5, 300, CaravanTracks.DEFAULT_SECONDS);
	}

	// ---- 1.47.0 (team C): finery, dye and travel journal
	/** 1.47.0: a dye in the owner's hand dyes his caravan's canvas, curtains and hangings (a water bucket washes them). */
	public boolean dyeing = true;
	/** 1.47.0: a feather, small flowers and a bell put on the horse by its owner (a plume, a garland, bells; shears take them off). */
	public boolean finery = true;
	/** Client (1.47.0): the collar's bells ring with the horse's steps. */
	public boolean bells = true;
	/** Client (1.47.0): how loud the bells ring, 0-1. */
	public double bellVolume = DEFAULT_BELL_VOLUME;
	/** Client (1.47.0): how many dyed textures are kept at once (each one a caravan type in a colour), 2-64. */
	public int dyedTextures = DEFAULT_DYED_TEXTURES;
	/** 1.47.0: the owners' travel journal counts (distance, time, biomes, fords...; {@code /caravane carnet}). */
	public boolean journal = true;
	/** 1.47.0: the advancements of the "Caravanes" tab are granted. */
	public boolean caravanAdvancements = true;
	public static final double DEFAULT_BELL_VOLUME = 0.35;
	public static final int DEFAULT_DYED_TEXTURES = 12;

	// ---- 1.48.0 (team C): the horse's armour
	/** 1.48.0: each owner may choose his horse's barding ({@code /caravane armure}); off: every horse wears its caravan's own. */
	public boolean armorChoice = true;
	/** Client (1.48.0): the cloth of the barding (caparison skirts, fringes) floats with the gait, within the details' distance. */
	public boolean armorCloth = true;

	// ---- 1.48.1 (team E): complete airs ({@link CaravanAirs})
	/** 1.48.1: on a trip, now and then, the driver whistles a whole air (with {@link #driverWhistles}); false: only the 1.44 short tunes. */
	public boolean fullTunes = true;
	/** Client (1.48.1): how loud the airs are, 0-1 (times the vehicles' sound volume). */
	public double fullTuneVolume = CaravanAirs.DEFAULT_VOLUME;
	/** 1.48.1: the shortest time from the end of one air to the start of the next (seconds), 30-1800. */
	public double fullTuneGapSeconds = CaravanAirs.DEFAULT_GAP_SECONDS;

	/** 1.48.1 (team E): clamps the values of the airs' block. */
	private void sanitizeAirs1481() {
		fullTuneVolume = clamp(fullTuneVolume, 0, 1, CaravanAirs.DEFAULT_VOLUME);
		fullTuneGapSeconds = clamp(fullTuneGapSeconds, CaravanAirs.MIN_GAP_SECONDS, CaravanAirs.MAX_GAP_SECONDS, CaravanAirs.DEFAULT_GAP_SECONDS);
	}

	// ---- 1.48.1 (team F): the lanterns really light the ground
	/**
	 * 1.48.1: while its outside lanterns are lit, a caravan really lights the ground and the walls about it: invisible light
	 * blocks set by the server in the air at its lanterns, moved with it, all taken back ({@link CaravanLanternLight}).
	 */
	public boolean lanternLight = true;
	/** 1.48.1: the light level of those blocks, 1-15. */
	public int lanternLightLevel = CaravanLanternLight.DEFAULT_LEVEL;

	/** 1.48.1 (team F): clamps the values of the lanterns' light. */
	private void sanitizeLight1481() {
		lanternLightLevel = CaravanLanternLight.level(lanternLightLevel);
	}

	// ---- 1.49.0 (équipe B): the camp (bivouac)
	/**
	 * 1.49.0: a caravan at a stop may pitch camp (Shift + right click on its horse, {@code /caravane camp}): the horse
	 * unhitched on its lead, the awning, the fire, the night in it ({@link CaravanCamp}).
	 */
	public boolean camp = true;
	/** 1.49.0: the camp's fire is a real campfire (cooks, lights, smokes), set and taken back by the server; off: no fire. */
	public boolean campFire = true;
	/** 1.49.0: at night, a right click on the inside of a camping caravan lies down in it (the night skipped, no spawn set). */
	public boolean campSleep = true;
	// 1.49.2 (équipe B): the furnished camp
	/**
	 * 1.49.2: the camp is furnished ({@link CaravanCampProps}): a rug, barrels (water, beer, the trunk's), a small table and
	 * its stools, logs about the fire, the pot or the spit, the horse's hay and trough, a lantern lit at night (a light
	 * block, as the 1.48.1 lights); all drawn by the caravan, nothing left in the world; off: the 1.49.0 camp.
	 */
	public boolean campProps = true;
	/** 1.49.2: the camp's cot under the awning (at night a click lies down on it, the night skipped; by day one sits on it). */
	public boolean campBed = true;

	/** 1.49.0 (équipe B): nothing to clamp (switches only); kept for the pattern. */
	private void sanitizeCamp149B() {
	}

	// ---- 1.49.0 (équipe A): patina, snow and dust ({@link CaravanPatina})
	/**
	 * 1.49.0: the mud and the dust gather on the caravans by the ground they travel on, washed by the rain and the fords (the
	 * server works the levels out; each client draws them, with its own value).
	 */
	public boolean patina = true;
	/** 1.49.0: multiplies how fast the mud and the dust gather (not the washing), 0-5 (0: they never gather). */
	public double patinaSpeed = 1.0;
	/** 1.49.0: the owner washes his caravan with a water bucket (it stays full) or a sponge, a right click on it. */
	public boolean patinaWash = true;
	/** Client (1.49.0): the dust behind the wheels, the rain's spray, the horse's breath in the cold, the snow falling at a gallop. */
	public boolean patinaParticles = true;

	/** 1.49.0 (équipe A): clamps the values of the patina's block. */
	private void sanitizePatina149() {
		patinaSpeed = clamp(patinaSpeed, 0, 5, 1.0);
	}

	/** 1.47.0 (team C): clamps the values of the finery's block. */
	private void sanitizeFinery147() {
		bellVolume = clamp(bellVolume, 0, 1, DEFAULT_BELL_VOLUME);
		dyedTextures = Math.max(2, Math.min(64, dyedTextures));
	}

	/** Clamps the values (NaN gives the default). */
	public CaravanSettings sanitize() {
		maxSpeed = clamp(maxSpeed, 0.05, 0.6, DEFAULT_MAX_SPEED);
		reverseSpeed = clamp(reverseSpeed, 0.01, 0.2, DEFAULT_REVERSE_SPEED);
		acceleration = clamp(acceleration, 0.2, 4.0, 1.0);
		renderDistance = clamp(renderDistance, 16, 512, 128);
		animationDistance = clamp(animationDistance, 0, 256, 64);
		detailDistance = clamp(detailDistance, 0, 256, 40);
		effectsDistance = clamp(effectsDistance, 0, 128, 32);
		particleChance = clamp(particleChance, 0, 2, 1);
		gearMode = CaravanGears.Mode.of(gearMode).id;
		slowSpeed = clamp(slowSpeed, 0.02, maxSpeed, Math.min(DEFAULT_SLOW_SPEED, maxSpeed));
		mediumSpeed = clamp(mediumSpeed, slowSpeed, maxSpeed, Math.max(slowSpeed, Math.min(DEFAULT_MEDIUM_SPEED, maxSpeed)));
		trunkRows = Math.max(1, Math.min(6, trunkRows));
		whistleRange = clamp(whistleRange, 8, 128, CaravanCall.DEFAULT_RANGE);
		chatterMinSeconds = clamp(chatterMinSeconds, 10, 600, CaravanChatter.DEFAULT_MIN_SECONDS);
		chatterMaxSeconds = clamp(chatterMaxSeconds, chatterMinSeconds, 900, CaravanChatter.DEFAULT_MAX_SECONDS);
		roadSpeed = clamp(roadSpeed, 0.5, 2.0, CaravanRoads.DEFAULT_ROAD);
		roughSpeed = clamp(roughSpeed, 0.2, 1.5, CaravanRoads.DEFAULT_ROUGH);
		// 1.44.0: the spurs
		spurs = Math.max(0, Math.min(CaravanSpurs.MAX_SPURS, spurs));
		spurBoost = clamp(spurBoost, 0.05, 1.0, CaravanSpurs.DEFAULT_BOOST);
		spurSeconds = clamp(spurSeconds, 0.5, 10.0, CaravanSpurs.DEFAULT_SECONDS);
		spurRecharge = clamp(spurRecharge, 1.0, 60.0, CaravanSpurs.DEFAULT_RECHARGE);
		swayScale = clamp(swayScale, 0, 3, DEFAULT_SWAY); // 1.44.0
		cameraRecenterSeconds = clamp(cameraRecenterSeconds, 0, 60, DEFAULT_RECENTER);
		lodDistance = clamp(lodDistance, 0, 256, DEFAULT_LOD_DISTANCE); // 1.45.0
		// 1.46.0: the companion horse
		bondPerBlock = clamp(bondPerBlock, 0, 1, HorseBond.DEFAULT_PER_BLOCK);
		bondPerPet = clamp(bondPerPet, 0, 50, HorseBond.DEFAULT_PER_PET);
		bondPerMeal = clamp(bondPerMeal, 0, 100, HorseBond.DEFAULT_PER_MEAL);
		if (!HorseBond.clean(bondHearts)) {
			bondHearts = HorseBond.sanitize(bondHearts);
		}
		petCooldownSeconds = clamp(petCooldownSeconds, 0, 600, HorseCare.DEFAULT_PET_COOLDOWN);
		mealCooldownSeconds = clamp(mealCooldownSeconds, 0, 600, HorseCare.DEFAULT_MEAL_COOLDOWN);
		bondWhistleBonus = clamp(bondWhistleBonus, 0, 64, HorseBond.DEFAULT_WHISTLE_BONUS);
		bondSpurBonus = Math.max(0, Math.min(CaravanSpurs.MAX_EXTRA, bondSpurBonus));
		bondRechargeCut = clamp(bondRechargeCut, 0, 0.8, HorseBond.DEFAULT_RECHARGE_CUT);
		fearRange = clamp(fearRange, 2, 32, HorseFear.DEFAULT_RANGE);
		sanitizeGround146(); // 1.46.0: slopes, fords, ruts, arrows
		sanitizeRoute147(); // 1.47 A: the destination, the following
		sanitizeFinery147(); // 1.47.0 (team C): finery, dye, journal
		sanitizeCargo147(); // 1.47.0 B: beasts, passengers, villages
		sanitizeAirs1481(); // 1.48.1 (team E): complete airs
		sanitizeLight1481(); // 1.48.1 (team F): the lanterns' light
		sanitizeCamp149B(); // 1.49.0 (équipe B): the camp
		sanitizePatina149(); // 1.49.0 (équipe A): the patina
		return this;
	}

	public CaravanGears.Mode gearMode() {
		return CaravanGears.Mode.of(gearMode);
	}

	/** The speed of a step (blocks per tick, negative backing up). */
	public double stepSpeed(int gear) {
		return CaravanGears.target(gear, slowSpeed, mediumSpeed, maxSpeed, Math.min(reverseSpeed, maxSpeed));
	}

	/** The movement values of these settings. */
	public CaravanMotion.Params motionParams() {
		CaravanMotion.Params p = new CaravanMotion.Params();
		p.maxSpeed = maxSpeed;
		p.reverseSpeed = Math.min(reverseSpeed, maxSpeed);
		p.accel *= acceleration;
		p.brake *= acceleration;
		p.drag *= Math.sqrt(acceleration);
		p.stopDrag *= acceleration;
		return p;
	}

	private static double clamp(double v, double lo, double hi, double def) {
		return Double.isNaN(v) ? def : Math.max(lo, Math.min(hi, v));
	}
}
