package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Predicate;

/**
 * 1.50.0 (équipe F) : la règle « une seule monture active par joueur » côté serveur, en Java pur (testée sans Minecraft) :
 * le registre des montures actives par propriétaire. Invoquer en remplace une autre ({@link #put} rend l'ancienne, à
 * renvoyer) ; une monture qui n'est pas celle du registre (un double revenu avec un tronçon, une copie) n'a pas le droit
 * d'exister ({@link #isActive} faux : elle disparaît). Les caravanes comptent aussi : le gestionnaire renvoie la caravane
 * active avant d'invoquer une monture, et la monture quand une caravane est invoquée.
 *
 * @param <T> la monture (l'entité côté jeu, un objet quelconque dans les tests)
 */
public final class MontureLedger<T> {
	private final Map<UUID, T> active = new HashMap<>();

	/** La monture active d'un joueur, ou null. */
	public T active(UUID owner) {
		return owner == null ? null : active.get(owner);
	}

	/** Enregistre la monture active d'un joueur ; rend la précédente (à renvoyer), ou null. */
	public T put(UUID owner, T mount) {
		T old = active.put(owner, mount);
		return old == mount ? null : old;
	}

	/** Cette monture est-elle celle du registre pour ce propriétaire ? (Sinon : un double, à faire disparaître.) */
	public boolean isActive(UUID owner, T mount) {
		return owner != null && mount != null && active.get(owner) == mount;
	}

	/** Oublie la monture d'un joueur si c'est celle-ci ; vrai si elle l'était. */
	public boolean remove(UUID owner, T mount) {
		return owner != null && active.remove(owner, mount);
	}

	/** Retire la monture d'un joueur quelle qu'elle soit ; la rend (à renvoyer), ou null. */
	public T take(UUID owner) {
		return owner == null ? null : active.remove(owner);
	}

	/** Oublie les montures qui vérifient {@code gone} (supprimées sans passer par le gestionnaire). */
	public int purge(Predicate<T> gone) {
		List<UUID> out = new ArrayList<>();
		for (Map.Entry<UUID, T> e : active.entrySet()) {
			if (gone.test(e.getValue())) {
				out.add(e.getKey());
			}
		}
		out.forEach(active::remove);
		return out.size();
	}

	public List<T> all() {
		return new ArrayList<>(active.values());
	}

	public List<UUID> owners() {
		return new ArrayList<>(active.keySet());
	}

	public int size() {
		return active.size();
	}

	public void clear() {
		active.clear();
	}
}
