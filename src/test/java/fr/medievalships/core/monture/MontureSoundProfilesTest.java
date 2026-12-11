package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.VehicleSoundProfile;

/**
 * 1.50.0 (équipe F) : les profils de sons des montures ({@code vehicles/sounds/monture_*.json}) se lisent sans avertissement,
 * ne nomment que des sons qui existent (ceux du mod ou les jetons de surface), ont peu de boucles (rien de pénible) et, pour
 * la moto et la locomobile, un moteur qui monte en hauteur avec la vitesse.
 */
public class MontureSoundProfilesTest {
	static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	static final String[] PROFILES = {"monture_animal", "monture_attele", "monture_traineau", "monture_vapeur", "monture_moteur", "monture_vent"};

	static JsonObject read(Path p) throws IOException {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	@Test
	void lesProfilsSeLisentEtNommentDesSonsQuiExistent() throws IOException {
		JsonObject sounds = read(ASSETS.resolve("sounds.json"));
		for (String id : PROFILES) {
			List<String> warnings = new ArrayList<>();
			VehicleSoundProfile p = VehicleSoundProfile.parse(id, read(ASSETS.resolve("vehicles/sounds/" + id + ".json")), warnings::add);
			assertTrue(warnings.isEmpty(), id + " : " + warnings);
			assertFalse(p.layers().isEmpty(), id);
			int loops = 0;
			for (VehicleSoundProfile.Layer l : p.layers()) {
				String s = l.sound();
				if (s.startsWith("@")) {
					assertTrue(s.equals(VehicleSoundProfile.SURFACE_STEP) || s.equals(VehicleSoundProfile.SURFACE_STEP_HEAVY), id + " " + s);
				} else {
					assertTrue(s.startsWith("medievalships:"), id + " " + s);
					assertTrue(sounds.has(s.substring("medievalships:".length())), id + " : son absent de sounds.json : " + s);
				}
				if (l.kind() == VehicleSoundProfile.Kind.LOOP) {
					loops++;
				}
			}
			assertTrue(loops <= 4, id + " : " + loops + " boucles");
		}
	}

	@Test
	void leMoteurMonteAvecLaVitesse() throws IOException {
		for (String id : new String[] {"monture_moteur", "monture_vapeur"}) {
			VehicleSoundProfile p = VehicleSoundProfile.parse(id, read(ASSETS.resolve("vehicles/sounds/" + id + ".json")), w -> {
			});
			boolean found = false;
			for (VehicleSoundProfile.Layer l : p.layers()) {
				if (l.kind() == VehicleSoundProfile.Kind.LOOP && l.sound().equals("medievalships:vehicle.steam.engine_loop")) {
					VehicleSoundProfile.Inputs still = new VehicleSoundProfile.Inputs(0, 0, 0, 0, false, false);
					VehicleSoundProfile.Inputs top = new VehicleSoundProfile.Inputs(1, 0, 0, 0, true, false);
					double slow = l.pitch().value(still), fast = l.pitch().value(top);
					double quiet = l.volume().value(still), loud = l.volume().value(top);
					assertTrue(fast > slow * 1.2, id + " : hauteur " + slow + " → " + fast);
					assertTrue(loud > quiet, id + " : volume " + quiet + " → " + loud);
					found = true;
				}
			}
			assertTrue(found, id);
		}
		assertEquals(6, PROFILES.length);
	}
}
