package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonParser;

/** 1.42.0: one vehicle's sound controller ({@link VehicleSoundMixer}): one loop instance per layer, never doubled. */
class VehicleSoundMixerTest {
	/** A sound output that records what it is asked, like the client's sound manager. */
	static final class Recorder implements VehicleSoundMixer.Output {
		static final class Loop {
			final String layer;
			float volume, pitch;
			boolean stopped, dropped;

			Loop(String layer) {
				this.layer = layer;
			}
		}

		final List<Loop> loops = new ArrayList<>();
		final List<String> once = new ArrayList<>();
		final List<float[]> onceValues = new ArrayList<>();
		boolean refuse;

		@Override
		public Object startLoop(VehicleSoundProfile.Layer layer, float volume, float pitch) {
			if (refuse) {
				return null;
			}
			Loop l = new Loop(layer.id());
			l.volume = volume;
			l.pitch = pitch;
			loops.add(l);
			return l;
		}

		@Override
		public boolean alive(Object handle) {
			Loop l = (Loop) handle;
			return !l.stopped && !l.dropped;
		}

		@Override
		public void updateLoop(Object handle, float volume, float pitch) {
			Loop l = (Loop) handle;
			assertTrue(!l.stopped, "an update to a stopped instance");
			l.volume = volume;
			l.pitch = pitch;
		}

		@Override
		public void stopLoop(Object handle) {
			((Loop) handle).stopped = true;
		}

		@Override
		public void playOnce(String sound, String anchor, double ox, double oy, double oz, float volume, float pitch) {
			once.add(sound + "@" + anchor);
			onceValues.add(new float[] {(float) ox, (float) oy, (float) oz, volume, pitch});
		}

		/** Instances playing now per layer (stopped or dropped ones excluded). */
		int live(String layer) {
			int n = 0;
			for (Loop l : loops) {
				if (l.layer.equals(layer) && !l.stopped && !l.dropped) {
					n++;
				}
			}
			return n;
		}
	}

	private static VehicleSoundProfile profile(String json) {
		return VehicleSoundProfile.parse("t", JsonParser.parseString(json).getAsJsonObject(), w -> {
			throw new AssertionError(w);
		});
	}

	private static final float[] NO_IMPACT = {0f, -1f};

	@Test
	void oneLoopInstancePerLayerWhateverHappens() {
		VehicleSoundProfile p = VehicleSoundProfiles.base();
		VehicleSoundMixer m = new VehicleSoundMixer(p, new Random(1));
		Recorder out = new Recorder();
		Random r = new Random(2);
		for (int t = 0; t < 4000; t++) {
			double speed = Math.max(0, Math.sin(t / 300.0)) * 0.4;
			m.tick(speed, 0.425, (r.nextDouble() - 0.5) * 6, r.nextDouble(), NO_IMPACT, 1, out);
			assertTrue(out.live("clapotis") <= 1, "never two instances of a loop (tick " + t + ")");
			assertTrue(m.liveLoops() <= 1);
		}
		assertEquals(1, out.live("clapotis"));
		assertEquals(1, m.loopsStarted(), "started once, then only updated");
		assertTrue(m.oneShots() > 10, "the creaks play: " + m.oneShots());
	}

	@Test
	void aDroppedInstanceIsReplacedOnceKnownDead() {
		VehicleSoundMixer m = new VehicleSoundMixer(VehicleSoundProfiles.base(), new Random(1));
		Recorder out = new Recorder();
		for (int t = 0; t < 40; t++) {
			m.tick(0.2, 0.425, 0, 0, NO_IMPACT, 1, out);
		}
		Object first = m.loopHandle("clapotis");
		assertNotNull(first);
		((Recorder.Loop) first).dropped = true; // the sound system stopped it (dimension change...)
		for (int t = 0; t < VehicleSoundMixer.DEAD_TICKS - 1; t++) {
			m.tick(0.2, 0.425, 0, 0, NO_IMPACT, 1, out);
			assertSame(first, m.loopHandle("clapotis"), "not replaced before it is known dead");
		}
		m.tick(0.2, 0.425, 0, 0, NO_IMPACT, 1, out);
		m.tick(0.2, 0.425, 0, 0, NO_IMPACT, 1, out);
		Object second = m.loopHandle("clapotis");
		assertNotNull(second);
		assertNotSame(first, second);
		assertEquals(1, out.live("clapotis"));
		assertEquals(2, m.loopsStarted());
	}

	@Test
	void loopsFadeInFollowAndFadeOut() {
		VehicleSoundProfile p = profile("""
				{"layers": [{"id": "vent", "kind": "loop", "sound": "minecraft:a", "fade_ticks": 10,
				  "volume": {"base": 1, "speed": [[0, 0], [1, 1]]}, "pitch": {"speed": [[0, 0.8], [1, 1.2]]},
				  "when": {"moving": true}}]}""");
		VehicleSoundMixer m = new VehicleSoundMixer(p, new Random(1));
		Recorder out = new Recorder();
		m.tick(0, 1, 0, 0, NO_IMPACT, 1, out);
		assertEquals(0, out.loops.size(), "stopped: the wind does not blow");
		m.tick(0.5, 1, 0, 0, NO_IMPACT, 1, out);
		assertEquals(1, out.loops.size());
		Recorder.Loop wind = out.loops.get(0);
		assertTrue(wind.volume <= 0.5 * 0.1 + 1e-6, "fading in: " + wind.volume);
		for (int t = 0; t < 20; t++) {
			m.tick(0.5, 1, 0, 0, NO_IMPACT, 1, out);
		}
		assertEquals(0.5, wind.volume, 1e-6);
		assertEquals(1.0, wind.pitch, 1e-6);
		m.tick(1, 1, 0, 0, NO_IMPACT, 1, out);
		assertEquals(1.0, wind.volume, 1e-6, "follows the speed every tick");
		assertEquals(1.2, wind.pitch, 1e-6);
		// stops: fades out over fade_ticks, then the instance is stopped
		for (int t = 0; t < 9; t++) {
			m.tick(0, 1, 0, 0, NO_IMPACT, 1, out);
			assertTrue(!wind.stopped);
		}
		m.tick(0, 1, 0, 0, NO_IMPACT, 1, out);
		m.tick(0, 1, 0, 0, NO_IMPACT, 1, out);
		assertTrue(wind.stopped);
		assertNull(m.loopHandle("vent"));
		// and back: a new single instance
		for (int t = 0; t < 5; t++) {
			m.tick(0.5, 1, 0, 0, NO_IMPACT, 1, out);
		}
		assertEquals(1, out.live("vent"));
		assertEquals(2, out.loops.size());
	}

	@Test
	void closeStopsEverythingAndNothingFollows() {
		VehicleSoundMixer m = new VehicleSoundMixer(VehicleSoundProfiles.base(), new Random(1));
		Recorder out = new Recorder();
		for (int t = 0; t < 30; t++) {
			m.tick(0.3, 0.425, 0, 0, NO_IMPACT, 1, out);
		}
		assertEquals(1, out.live("clapotis"));
		m.close(out);
		assertEquals(0, out.live("clapotis"));
		assertEquals(0, m.liveLoops());
		int sounds = out.loops.size() + out.once.size();
		for (int t = 0; t < 500; t++) {
			m.tick(0.3, 0.425, 3, 1, new float[] {1f, t}, 1, out);
		}
		assertEquals(sounds, out.loops.size() + out.once.size(), "a closed controller plays nothing");
		m.close(out); // twice: harmless
	}

	@Test
	void unknownSoundIsRetriedRarelyNotEveryTick() {
		VehicleSoundMixer m = new VehicleSoundMixer(VehicleSoundProfiles.base(), new Random(1));
		Recorder out = new Recorder();
		out.refuse = true;
		for (int t = 0; t < VehicleSoundMixer.RETRY_TICKS - 5; t++) {
			m.tick(0.3, 0.425, 0, 0, NO_IMPACT, 1, out);
		}
		out.refuse = false;
		m.tick(0.3, 0.425, 0, 0, NO_IMPACT, 1, out);
		assertEquals(0, out.loops.size(), "waits before trying again");
		for (int t = 0; t < 10; t++) {
			m.tick(0.3, 0.425, 0, 0, NO_IMPACT, 1, out);
		}
		assertEquals(1, out.loops.size());
	}

	@Test
	void randomLayersAreIrregularAndFollowTheirRate() {
		VehicleSoundProfile p = profile("""
				{"layers": [{"id": "c", "kind": "random", "sound": "minecraft:a", "interval": [40, 120], "spread": [2, 0, 6],
				  "rate": {"speed": [[0, 1], [1, 4]]}, "volume": {"base": 0.8, "jitter": 0.2}, "pitch": {"jitter": 0.1}}]}""");
		Recorder slow = new Recorder(), fast = new Recorder();
		VehicleSoundMixer a = new VehicleSoundMixer(p, new Random(3)), b = new VehicleSoundMixer(p, new Random(3));
		for (int t = 0; t < 12000; t++) {
			a.tick(0, 1, 0, 0, NO_IMPACT, 1, slow);
			b.tick(1, 1, 0, 0, NO_IMPACT, 1, fast);
		}
		// interval 40-120 ticks at rate 1: about 150 sounds in 12000 ticks; four times as many at full speed
		assertTrue(slow.once.size() > 100 && slow.once.size() < 200, "slow: " + slow.once.size());
		assertTrue(fast.once.size() > 3 * slow.once.size(), "fast: " + fast.once.size());
		Set<Float> volumes = new HashSet<>(), pitches = new HashSet<>();
		for (float[] v : slow.onceValues) {
			assertTrue(Math.abs(v[0]) <= 2 && v[1] == 0 && Math.abs(v[2]) <= 6, "within the spread");
			assertTrue(v[3] >= 0.8f * 0.8f - 1e-6 && v[3] <= 0.8f * 1.2f + 1e-6, "jittered volume " + v[3]);
			volumes.add(v[3]);
			pitches.add(v[4]);
		}
		assertTrue(volumes.size() > 50 && pitches.size() > 50, "never the same creak");
	}

	@Test
	void impactsPlayOncePerCollisionLouderWhenHarder() {
		VehicleSoundMixer m = new VehicleSoundMixer(VehicleSoundProfiles.base(), new Random(1));
		Recorder out = new Recorder();
		m.tick(0, 0.425, 0, 0, new float[] {1f, 50f}, 1, out); // before this controller existed: not played
		for (int t = 0; t < 10; t++) {
			m.tick(0, 0.425, 0, 0, new float[] {1f, 50f}, 1, out);
		}
		assertEquals(0, out.once.stream().filter(s -> s.startsWith("minecraft:entity.generic.hurt")).count());
		m.tick(0, 0.425, 0, 0, new float[] {0.2f, 100f}, 1, out);
		for (int t = 0; t < 10; t++) {
			m.tick(0, 0.425, 0, 0, new float[] {0.2f, 100f}, 1, out);
		}
		m.tick(0, 0.425, 0, 0, new float[] {1f, 200f}, 1, out);
		m.tick(0, 0.425, 0, 0, new float[] {0.05f, 300f}, 1, out); // below "min": silent
		List<float[]> hits = new ArrayList<>();
		for (int i = 0; i < out.once.size(); i++) {
			if (out.once.get(i).equals("minecraft:entity.generic.hurt@bow")) {
				hits.add(out.onceValues.get(i));
			}
		}
		assertEquals(2, hits.size());
		assertTrue(hits.get(1)[3] > hits.get(0)[3], "the harder hit is louder");
	}

	@Test
	void masterVolumeScalesAndZeroSilences() {
		VehicleSoundMixer m = new VehicleSoundMixer(VehicleSoundProfiles.base(), new Random(1));
		Recorder out = new Recorder();
		for (int t = 0; t < 40; t++) {
			m.tick(0.2, 0.425, 0, 0, NO_IMPACT, 0.5, out);
		}
		float half = out.loops.get(0).volume;
		for (int t = 0; t < 40; t++) {
			m.tick(0.2, 0.425, 0, 0, NO_IMPACT, 1, out);
		}
		assertEquals(half * 2, out.loops.get(0).volume, 1e-5);
		for (int t = 0; t < 40; t++) {
			m.tick(0.2, 0.425, 0, 0, NO_IMPACT, 0, out);
		}
		assertEquals(0, out.live("clapotis"), "volume 0: the loop stops");
	}

	@Test
	void inputsAreNormalised() {
		VehicleSoundProfile.Inputs in = VehicleSoundMixer.inputs(-0.2, 0.4, -6, 0.004, 3);
		assertEquals(0.5, in.speed(), 1e-12);
		assertEquals(1, in.turn(), 1e-12);
		assertEquals(1, in.accel(), 1e-12);
		assertEquals(1, in.rough(), 1e-12);
		assertTrue(in.moving());
		assertTrue(in.accelerating());
		VehicleSoundProfile.Inputs still = VehicleSoundMixer.inputs(0, 0, 0, -1, -1);
		assertEquals(0, still.speed(), 1e-12);
		assertEquals(-1, still.accel(), 1e-12);
		assertTrue(!still.moving() && !still.accelerating());
	}

	/** The test profiles of src/test/resources/vehicle_sounds. */
	static final class VehicleSoundProfiles {
		static VehicleSoundProfile base() {
			return VehicleSoundProfile.resolve("test_base", VehicleSoundProfileTest.FILES, w -> {
				throw new AssertionError(w);
			});
		}
	}
}
