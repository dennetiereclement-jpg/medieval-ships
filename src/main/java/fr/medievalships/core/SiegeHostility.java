package fr.medievalships.core;

import java.util.Set;

/**
 * Who a siege engine hurts in combat mode (1.41.0, {@code "siegeCombat": "combat"}): the enemies of PvE only. Plain Java,
 * decided from what the server knows of the target ({@link Target}):
 * <ol>
 * <li>never a player, never something dead or not alive, never a member of the shooter's team (scoreboard);</li>
 * <li>the rule of the user's own mods when they gave one ({@code BatailleApi.setHostilityRule}: their factions or groups),
 * which has the last word for everything else;</li>
 * <li>else a hostile monster, or an entity marked enemy: with the configured tag ({@code /tag @e add ennemi}) or in the
 * configured team.</li>
 * </ol>
 * Villagers, animals, golems and every other creature without the mark are never hurt.
 */
public final class SiegeHostility {
	/**
	 * What decides about one target: is it a player, a living creature still alive, a hostile monster, its command tags,
	 * its team's name (null: none), and the verdict of the user's rule (null: no rule, or no opinion).
	 */
	public record Target(boolean player, boolean living, boolean alive, boolean hostileMonster, Set<String> tags, String team, Boolean ruleVerdict) {
	}

	private SiegeHostility() {
	}

	/** May the engine of a shooter in {@code shooterTeam} (null: none) hurt this target? */
	public static boolean hurts(Target t, String shooterTeam, String enemyTag, String enemyTeam) {
		if (t == null || t.player() || !t.living() || !t.alive()) {
			return false;
		}
		if (shooterTeam != null && !shooterTeam.isEmpty() && shooterTeam.equals(t.team())) {
			return false;
		}
		if (t.ruleVerdict() != null) {
			return t.ruleVerdict();
		}
		if (t.hostileMonster()) {
			return true;
		}
		if (enemyTag != null && !enemyTag.isBlank() && t.tags() != null && t.tags().contains(enemyTag.trim())) {
			return true;
		}
		return enemyTeam != null && !enemyTeam.isBlank() && enemyTeam.trim().equals(t.team());
	}
}
