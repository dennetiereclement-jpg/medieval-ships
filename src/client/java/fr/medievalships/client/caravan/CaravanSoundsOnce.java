package fr.medievalships.client.caravan;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.client.sound.SoundInstance;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.core.VehicleSoundSettings;
import fr.medievalships.data.ConfigManager;

/**
 * The caravans' one-shot sounds played by their own code (1.42.0, client): the driver's mouth and leather noises and the
 * horse's at a change of step, the step of each hoof where it lands. Every sound is checked against the resource packs
 * first (an event that is missing stays silent, nothing is logged twice), follows the vehicles' sound settings (on/off, the
 * volume) and can wait a few ticks (the reins snap after the click of the tongue).
 */
public final class CaravanSoundsOnce {
	private record Pending(String sound, Vec3d pos, float volume, float pitch, int ticks) {
	}

	private static final List<Pending> PENDING = new ArrayList<>();
	/** Sounds played (tests, the gametest's log) and sounds skipped because their event is missing. */
	public static int played, missing;
	/** The last few sounds asked for, newest last (the gametest's log). */
	public static final List<String> RECENT = new ArrayList<>();

	private CaravanSoundsOnce() {
	}

	private static VehicleSoundSettings settings() {
		VehicleSoundSettings s = ConfigManager.server().vehicleSounds;
		return s == null ? new VehicleSoundSettings() : s;
	}

	/** Plays a sound event now (or in {@code delayTicks}), at a world position; silent when it is not in the resource packs. */
	public static void play(String sound, Vec3d pos, float volume, float pitch, int delayTicks) {
		if (delayTicks > 0) {
			PENDING.add(new Pending(sound, pos, volume, pitch, delayTicks));
			return;
		}
		MinecraftClient mc = MinecraftClient.getInstance();
		VehicleSoundSettings s = settings();
		if (mc.getSoundManager() == null || !s.enabled || s.volume <= 0) {
			return;
		}
		Identifier id = Identifier.tryParse(sound);
		if (id == null || mc.getSoundManager().get(id) == null) {
			missing++;
			return;
		}
		remember(sound);
		played++;
		mc.getSoundManager().play(new PositionedSoundInstance(SoundEvent.of(id), SoundCategory.NEUTRAL, (float) (volume * s.volume),
				Math.max(0.5f, Math.min(2f, pitch)), SoundInstance.createRandom(), pos.x, pos.y, pos.z));
	}

	/**
	 * The step of a hoof landing at a world position: the step sound of the block under it (nothing over air or a fluid),
	 * quieter at the walk, firmer at the gallop.
	 */
	public static boolean step(ClientWorld world, Vec3d pos, Vec3d heard, float volume, float pitch) {
		VehicleSoundSettings s = settings();
		MinecraftClient mc = MinecraftClient.getInstance();
		if (world == null || mc.getSoundManager() == null || !s.enabled || s.volume <= 0) {
			return false;
		}
		BlockState ground = ground(world, pos);
		if (ground == null) {
			return false;
		}
		BlockSoundGroup group = ground.getSoundGroup();
		remember("@sabot");
		played++;
		mc.getSoundManager().play(new PositionedSoundInstance(group.getStepSound(), SoundCategory.NEUTRAL,
				(float) (volume * group.getVolume() * 0.7f * s.volume), Math.max(0.5f, Math.min(2f, pitch * group.getPitch())),
				SoundInstance.createRandom(), heard.x, heard.y, heard.z));
		return true;
	}

	/** The block under a point (the one it is in, else down to two blocks below), or null when only air or fluids. */
	@Nullable
	public static BlockState ground(ClientWorld w, Vec3d p) {
		BlockPos.Mutable pos = new BlockPos.Mutable();
		for (int k = 0; k <= 2; k++) {
			pos.set(Math.floor(p.x), Math.floor(p.y - 0.2) - k, Math.floor(p.z));
			BlockState state = w.getBlockState(pos);
			if (!state.isAir() && state.getFluidState().isEmpty()) {
				return state;
			}
		}
		return null;
	}

	/** The sounds waiting for their tick (called once per client tick). */
	public static void tick() {
		if (PENDING.isEmpty()) {
			return;
		}
		List<Pending> due = new ArrayList<>();
		for (Iterator<Pending> it = PENDING.iterator(); it.hasNext();) {
			Pending p = it.next();
			if (p.ticks() <= 1) {
				due.add(p);
				it.remove();
			}
		}
		for (int i = 0; i < PENDING.size(); i++) {
			Pending p = PENDING.get(i);
			PENDING.set(i, new Pending(p.sound(), p.pos(), p.volume(), p.pitch(), p.ticks() - 1));
		}
		for (Pending p : due) {
			play(p.sound(), p.pos(), p.volume(), p.pitch(), 0);
		}
	}

	/** Forgets the waiting sounds (a world left). */
	public static void clear() {
		PENDING.clear();
	}

	private static void remember(String sound) {
		RECENT.add(sound);
		if (RECENT.size() > 24) {
			RECENT.remove(0);
		}
	}
}
