package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeSet;
import java.util.stream.Stream;

import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.54.1 (équipe R, R9) : les mâchoires restent accrochées à la tête. Garde-fou de {@code tools/montures/jaw_check.py}
 * (équipe A2), mêmes critères, pour qu'un modèle qui détache sa mâchoire fasse échouer les tests au lieu d'attendre qu'on
 * relance l'outil à la main.
 * <p>
 * Chaque monture dont le modèle a un os {@code jaw} et un os {@code head} : la mâchoire s'ouvre comme dans
 * {@link MontureRig} (rotation négative en x de l'os jaw, le bout descend), de 0 à 25° de 5 en 5. La tête (head et ses os,
 * sans jaw) et la mâchoire (jaw et ses os) sont projetées en silhouettes, de profil et de trois-quarts (30° vers l'avant et
 * vers l'arrière), au dixième de pixel. Dans chaque colonne, on part du haut de la mâchoire et on monte : le « jour » est la
 * hauteur de fond traversée avant de rencontrer la tête.
 * <ul>
 * <li>Charnière : dans les colonnes de l'arrière de la mâchoire (les derniers 15 % de sa longueur, 1,5 px au moins), le jour
 * reste sous 0,2 px à toutes les ouvertures et dans les trois vues.
 * <li>Bouche fermée (0°, de profil) : dans toutes les colonnes où la tête passe au-dessus de la mâchoire, le jour reste sous
 * 0,2 px : on ne voit pas le fond à travers la bouche.
 * </ul>
 * Une mâchoire faite à la main (détachée, ou tournant loin de sa charnière) prouve que ces contrôles la voient. Les cubes sont
 * lus comme par {@link BbModel} ({@code inflate} compris ; {@code jaw_check.py} l'ignore, aucune tête n'en a).
 */
public class MontureMachoireTest {
	static final Path MODELS = MontureRouesTest.MODELS;
	/** Le pas de la grille (px), le seuil du jour (px), la marge d'un cube dans sa silhouette (px). */
	static final double RES = 0.1, SEUIL = 0.2, EPS = 0.02;
	/** Les ouvertures contrôlées (degrés) : jusqu'à 12° au repos et au trot, jusqu'à 25° pendant les réactions. */
	static final int PAS = 5, MAX = 25;
	static final String[] VUES = {"profil", "3/4 avant", "3/4 arrière"};
	static final double[] AZIMUTS = {0, 30, -30};
	/** Les animaux à mâchoire en 1.54.1 : le test vérifie qu'il les trouve tous (un os renommé ne passe pas en silence). */
	static final String[] ANIMAUX = {"chameau_vapeur", "coureur_vapeur", "loup_vapeur", "raptor_mecanique", "smilodon_vapeur", "tortue_mecanique",
			"triceratops_mecanique"};

	/** Ce que mesure le contrôle : le jour de la charnière [ouverture / PAS][vue], celui de la bouche fermée, ses colonnes. */
	record Mesure(String id, double[][] charniere, double bouche, int colonnes) {
		boolean charniereOk() {
			return Arrays.stream(charniere).flatMapToDouble(Arrays::stream).allMatch(j -> j <= SEUIL);
		}

		boolean boucheOk() {
			return bouche <= SEUIL;
		}

		/** Le pire jour de la charnière, toutes ouvertures et vues. */
		double pireCharniere() {
			return Arrays.stream(charniere).flatMapToDouble(Arrays::stream).max().orElse(0);
		}

		String texte() {
			StringBuilder s = new StringBuilder(id);
			for (int a = 0; a < charniere.length; a++) {
				s.append(String.format(Locale.ROOT, "%n  %2d°  charnière %s (", a * PAS, Arrays.stream(charniere[a]).allMatch(j -> j <= SEUIL) ? "ok" : "ÉCHEC"));
				for (int v = 0; v < VUES.length; v++) {
					s.append(String.format(Locale.ROOT, "%s%s %.2f px", v > 0 ? ", " : "", VUES[v], charniere[a][v]));
				}
				s.append(')');
				if (a == 0) {
					s.append(String.format(Locale.ROOT, "%n       bouche fermée %s (jour le plus grand %.2f px de profil, %d colonnes au-delà de %.1f px)",
							boucheOk() ? "ok" : "ÉCHEC : on voit le fond", bouche, colonnes, SEUIL));
				}
			}
			return s.toString();
		}
	}

	/** Le contrôle d'un modèle ; null s'il n'a pas d'os jaw ou head. */
	static Mesure controle(String id, JsonObject json) {
		MontureVolumes m = new MontureVolumes(json);
		int jaw = m.bone("jaw"), head = m.bone("head");
		if (jaw < 0 || head < 0) {
			return null;
		}
		List<Integer> tete = new ArrayList<>(), mach = new ArrayList<>();
		for (int k = 0; k < m.cubes.size(); k++) {
			MontureVolumes.Cube c = m.cubes.get(k);
			if (!c.faces) {
				continue;
			}
			if (c.in(jaw)) {
				mach.add(k);
			} else {
				// la tête : le premier de head ou jaw en remontant les os est head
				for (int b : c.chain) {
					if (b == jaw) {
						break;
					}
					if (b == head) {
						tete.add(k);
						break;
					}
				}
			}
		}
		double[][] charniere = new double[MAX / PAS + 1][VUES.length];
		double bouche = 0;
		int colonnes = 0;
		for (int a = 0; a * PAS <= MAX; a++) {
			double[][] w = m.world(Map.of("jaw", new double[] {-a * PAS, 0, 0}));
			List<double[][]> ct = new ArrayList<>(), cj = new ArrayList<>();
			for (int k : tete) {
				ct.add(MontureVolumes.coins(m.box(k, w)));
			}
			for (int k : mach) {
				cj.add(MontureVolumes.coins(m.box(k, w)));
			}
			for (int v = 0; v < VUES.length; v++) {
				Silhouettes s = new Silhouettes(ct, cj, AZIMUTS[v]);
				double back = Double.NEGATIVE_INFINITY, front = Double.POSITIVE_INFINITY;
				for (int c = 0; c < s.w; c++) {
					if (s.any(s.j, c)) {
						back = Math.max(back, s.hs[c]);
						front = Math.min(front, s.hs[c]);
					}
				}
				boolean[] zone = new boolean[s.w];
				for (int c = 0; c < s.w; c++) {
					zone[c] = s.hs[c] >= back - Math.max(1.5, 0.15 * (back - front));
				}
				charniere[a][v] = s.jours(zone).stream().mapToDouble(Double::doubleValue).max().orElse(0);
				if (v == 0 && a == 0) {
					List<Double> b = s.jours(null);
					bouche = b.stream().mapToDouble(Double::doubleValue).max().orElse(0);
					colonnes = (int) b.stream().filter(j -> j > SEUIL).count();
				}
			}
		}
		return new Mesure(id, charniere, bouche, colonnes);
	}

	/**
	 * Les silhouettes de la tête et de la mâchoire dans une vue (lignes : y vers le haut ; colonnes : l'axe horizontal de la
	 * vue, vers l'arrière de profil), chaque cube rempli comme l'enveloppe convexe de ses coins projetés.
	 */
	static final class Silhouettes {
		final boolean[][] t, j;
		final double[] hs, vs;
		final int w, h;
		private final double h0, v0;

		Silhouettes(List<double[][]> ct, List<double[][]> cj, double az) {
			double a = Math.toRadians(az), ux = -Math.sin(a), uz = Math.cos(a);
			List<double[][]> pt = proj(ct, ux, uz), pj = proj(cj, ux, uz);
			double mh = Double.POSITIVE_INFINITY, mv = Double.POSITIVE_INFINITY, xh = Double.NEGATIVE_INFINITY, xv = Double.NEGATIVE_INFINITY;
			for (List<double[][]> l : List.of(pt, pj)) {
				for (double[][] poly : l) {
					for (double[] p : poly) {
						mh = Math.min(mh, p[0]);
						mv = Math.min(mv, p[1]);
						xh = Math.max(xh, p[0]);
						xv = Math.max(xv, p[1]);
					}
				}
			}
			h0 = mh - 1;
			v0 = mv - 1;
			w = (int) ((xh + 1 - h0) / RES) + 1;
			h = (int) ((xv + 1 - v0) / RES) + 1;
			hs = new double[w];
			vs = new double[h];
			for (int i = 0; i < w; i++) {
				hs[i] = h0 + (i + 0.5) * RES;
			}
			for (int i = 0; i < h; i++) {
				vs[i] = v0 + (i + 0.5) * RES;
			}
			t = fill(pt);
			j = fill(pj);
		}

		private static List<double[][]> proj(List<double[][]> cubes, double ux, double uz) {
			List<double[][]> out = new ArrayList<>();
			for (double[][] c : cubes) {
				double[][] p = new double[c.length][];
				for (int i = 0; i < c.length; i++) {
					p[i] = new double[] {c[i][0] * ux + c[i][2] * uz, c[i][1]};
				}
				out.add(p);
			}
			return out;
		}

		private boolean[][] fill(List<double[][]> polys) {
			boolean[][] m = new boolean[h][w];
			for (double[][] poly : polys) {
				List<double[]> hull = enveloppe(poly);
				if (hull.size() < 3) {
					continue;
				}
				double x0 = Double.POSITIVE_INFINITY, y0 = Double.POSITIVE_INFINITY, x1 = Double.NEGATIVE_INFINITY, y1 = Double.NEGATIVE_INFINITY;
				for (double[] p : hull) {
					x0 = Math.min(x0, p[0]);
					y0 = Math.min(y0, p[1]);
					x1 = Math.max(x1, p[0]);
					y1 = Math.max(y1, p[1]);
				}
				int i0 = Math.max(0, (int) ((x0 - h0) / RES) - 1), i1 = Math.min(w, (int) ((x1 - h0) / RES) + 2);
				int j0 = Math.max(0, (int) ((y0 - v0) / RES) - 1), j1 = Math.min(h, (int) ((y1 - v0) / RES) + 2);
				for (int r = j0; r < j1; r++) {
					for (int c = i0; c < i1; c++) {
						boolean ok = true;
						for (int k = 0; k < hull.size() && ok; k++) {
							double[] p = hull.get((k + hull.size() - 1) % hull.size()), q = hull.get(k);
							double ex = q[0] - p[0], ey = q[1] - p[1], n = Math.hypot(ex, ey);
							if (n < 1e-9) {
								continue;
							}
							ok = (ex * (vs[r] - p[1]) - ey * (hs[c] - p[0])) / n >= -EPS;
						}
						m[r][c] |= ok;
					}
				}
			}
			return m;
		}

		/** L'enveloppe convexe (sens direct), points arrondis au millionième comme dans l'outil. */
		static List<double[]> enveloppe(double[][] pts) {
			TreeSet<double[]> set = new TreeSet<>((a, b) -> a[0] != b[0] ? Double.compare(a[0], b[0]) : Double.compare(a[1], b[1]));
			for (double[] p : pts) {
				set.add(new double[] {Math.rint(p[0] * 1e6) / 1e6, Math.rint(p[1] * 1e6) / 1e6});
			}
			List<double[]> s = new ArrayList<>(set);
			if (s.size() < 3) {
				return s;
			}
			List<double[]> lo = new ArrayList<>(), hi = new ArrayList<>();
			for (double[] p : s) {
				while (lo.size() >= 2 && cross(lo.get(lo.size() - 2), lo.get(lo.size() - 1), p) <= 0) {
					lo.remove(lo.size() - 1);
				}
				lo.add(p);
			}
			for (int i = s.size() - 1; i >= 0; i--) {
				double[] p = s.get(i);
				while (hi.size() >= 2 && cross(hi.get(hi.size() - 2), hi.get(hi.size() - 1), p) <= 0) {
					hi.remove(hi.size() - 1);
				}
				hi.add(p);
			}
			List<double[]> out = new ArrayList<>(lo.subList(0, lo.size() - 1));
			out.addAll(hi.subList(0, hi.size() - 1));
			return out;
		}

		private static double cross(double[] o, double[] a, double[] b) {
			return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
		}

		boolean any(boolean[][] m, int c) {
			for (int r = 0; r < h; r++) {
				if (m[r][c]) {
					return true;
				}
			}
			return false;
		}

		/** Le jour au-dessus de la mâchoire dans chaque colonne de {@code zone} (toutes si null) où la tête passe au-dessus. */
		List<Double> jours(boolean[] zone) {
			List<Double> out = new ArrayList<>();
			for (int c = 0; c < w; c++) {
				if (zone != null && !zone[c]) {
					continue;
				}
				int jt = -1;
				for (int r = h - 1; r >= 0 && jt < 0; r--) {
					if (j[r][c]) {
						jt = r;
					}
				}
				if (jt < 0 || !any(t, c)) {
					continue;
				}
				for (int r = jt + 1; r < h; r++) {
					if (t[r][c]) {
						out.add((r - jt - 1) * RES);
						break;
					}
				}
			}
			return out;
		}
	}

	// ------------------------------------------------------------------ les montures

	static List<String> machoires() throws IOException {
		List<String> ids = new ArrayList<>();
		try (Stream<Path> files = Files.list(MODELS)) {
			for (Path p : files.sorted().toList()) {
				String f = p.getFileName().toString();
				if (f.endsWith(".bbmodel") && !f.endsWith("_lod.bbmodel")) {
					JsonObject json = JsonParser.parseString(Files.readString(p, StandardCharsets.UTF_8)).getAsJsonObject();
					MontureVolumes m = new MontureVolumes(json);
					if (m.bone("jaw") >= 0 && m.bone("head") >= 0) {
						ids.add(f.substring(0, f.length() - ".bbmodel".length()));
					}
				}
			}
		}
		return ids;
	}

	static Mesure controle(String id) throws IOException {
		return controle(id, JsonParser.parseString(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject());
	}

	@Test
	void lesAnimauxAMachoireSontTousControles() throws IOException {
		List<String> ids = machoires();
		for (String id : ANIMAUX) {
			assertTrue(ids.contains(id), id + " : plus d'os jaw sous head ? (" + ids + ")");
		}
	}

	@TestFactory
	Stream<DynamicTest> chaqueMachoireResteAccrochee() throws IOException {
		return machoires().stream().map(id -> DynamicTest.dynamicTest(id, () -> {
			Mesure r = controle(id);
			System.out.println(r.texte());
			assertTrue(r.boucheOk(), id + " : on voit le fond à travers la bouche fermée, de profil (" + fmt(r.bouche) + " px, " + r.colonnes
					+ " colonnes au-delà de 0,2 px)\n" + r.texte());
			assertTrue(r.charniereOk(), id + " : la mâchoire se décolle de la tête à l'ouverture (jour de " + fmt(r.pireCharniere())
					+ " px à l'arrière)\n" + r.texte());
		}));
	}

	// ------------------------------------------------------------------ des mâchoires faites à la main

	/**
	 * Une tête de 6 px de large : un crâne posé sur la mâchoire (y 4..8, z -10..-1,5) et une mâchoire (y 2..4, z -10..-1) qui
	 * pivote autour de {@code pivot} ; {@code branche} : une branche montante dans le crâne à l'arrière de la mâchoire (la
	 * charnière cachée), qui dépasse un peu derrière lui. {@code jour} : la mâchoire descend d'autant sous le crâne.
	 */
	static JsonObject tete(double[] pivot, boolean branche, double jour) {
		JsonArray els = new JsonArray();
		String crane = MontureVolumes.cube(els, "crane", -3, 4, -10, 3, 8, -1.5);
		List<Object> mach = new ArrayList<>();
		mach.add(MontureVolumes.cube(els, "machoire", -2.5, 2 - jour, -10, 2.5, 4 - jour, -1));
		if (branche) {
			mach.add(MontureVolumes.cube(els, "branche", -2.5, 2 - jour, -2.5, 2.5, 6, -0.5));
		}
		JsonObject jaw = MontureVolumes.os("jaw", pivot[0], pivot[1], pivot[2], mach.toArray());
		JsonObject head = MontureVolumes.os("head", 0, 6, -2, crane, jaw);
		JsonObject body = MontureVolumes.os("body", 0, 0, 0, MontureVolumes.cube(els, "cou", -2, 2, 0, 2, 8, 6), head);
		return MontureVolumes.modele(els, body);
	}

	@Test
	void uneMachoireBienAccrocheePasse() {
		// la branche monte dans le crâne et la mâchoire tourne autour d'un point de la branche caché dans le crâne
		Mesure r = controle("faite_main", tete(new double[] {0, 5, -1.5}, true, 0));
		assertTrue(r.boucheOk(), r.texte());
		assertTrue(r.charniereOk(), r.texte());
	}

	@Test
	void uneMachoireDetacheeEstVue() {
		// 1 px de jour sous le crâne : fermée, on voit le fond, et l'arrière ne touche pas la tête
		Mesure r = controle("faite_main", tete(new double[] {0, 5, -1.5}, false, 1));
		assertFalse(r.boucheOk(), r.texte());
		assertEquals(1.0, r.bouche, 0.11, r.texte());
		assertTrue(r.colonnes > 50, r.texte());
		assertFalse(r.charniereOk(), r.texte());
		assertEquals(1.0, r.charniere[0][0], 0.11, r.texte());
	}

	@Test
	void uneMachoireQuiTourneLoinDeSaCharniereEstVue() {
		// fermée, elle est collée au crâne ; son pivot est 3 px sous elle et en arrière (le défaut du tricératops avant la
		// 1.54.1) : en s'ouvrant, son arrière descend et le jour apparaît
		Mesure r = controle("faite_main", tete(new double[] {0, -1, 1}, false, 0));
		assertTrue(r.boucheOk(), r.texte());
		for (int v = 0; v < VUES.length; v++) {
			assertTrue(r.charniere[0][v] <= SEUIL, r.texte());
		}
		assertFalse(r.charniereOk(), r.texte());
		assertTrue(r.charniere[MAX / PAS][0] > 1, r.texte());
	}

	private static String fmt(double v) {
		return String.format(Locale.ROOT, "%.2f", v).replace('.', ',');
	}
}
