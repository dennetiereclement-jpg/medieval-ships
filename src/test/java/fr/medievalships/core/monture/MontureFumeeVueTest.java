package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.PilotCameraRig;
import fr.medievalships.core.VehicleFraming;

/**
 * 1.54.2 (équipe R) : la fumée ne passe plus devant la caméra de celui qui pilote ({@link MontureFumeeVue}).
 * <p>
 * Chaque monture qui fume, dans son repère (l'avant vers +z), roule tout droit à l'arrêt, au pas et à sa course. La caméra
 * est placée comme celle du pilotage la place : derrière le point visé, à la distance et à la hauteur de la fiche (réglages
 * par défaut, sans zoom). La fumée naît à ses repères {@code smoke_*} comme {@code MontureClientFx} la fait naître (la moitié
 * de la vitesse de la monture, un écart au hasard, la montée selon l'effort), les jets de vapeur comme
 * {@code MontureVieClient} les fait jaillir.
 */
public class MontureFumeeVueTest {
	static final Path FICHES = Path.of("src/main/resources/data/medievalships/montures");
	static final Path MODELS = Path.of("src/main/resources/assets/medievalships/models/entity/montures");
	/** Les deux montures que V1 a vues enfumer la caméra. */
	static final String[] VUES_PAR_V1 = {"loup_vapeur", "fourgon_blinde"};

	/** Une monture qui fume, posée à l'origine, et la caméra de pilotage derrière elle. */
	record Scene(String id, MontureFiche fiche, List<double[]> smokes, double[] eye, double[] focus, double walk, double top) {
		double visee() {
			return Math.sqrt(Math.pow(eye[0] - focus[0], 2) + Math.pow(eye[1] - focus[1], 2) + Math.pow(eye[2] - focus[2], 2));
		}
	}

	static List<Scene> scenes() throws IOException {
		List<Scene> out = new ArrayList<>();
		try (Stream<Path> files = Files.list(FICHES)) {
			for (Path p : files.sorted().toList()) {
				String id = p.getFileName().toString().replace(".json", "");
				MontureFiche f = MontureFiche.parse(id, Files.readString(p, StandardCharsets.UTF_8));
				if (f.fumee() == null || "aucune".equals(f.fumee())) {
					continue;
				}
				MontureModelInfo info = MontureModelInfo.parse(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8), f.echelle());
				if (info.smokes().isEmpty()) {
					continue;
				}
				MontureMotion.Params s = MontureMotion.Params.of(f, f.vitesse(), info, null, null, null);
				// le point visé et la caméra : MontureEntity#focusLocal et #cameraFraming (réglages par défaut)
				double[] b = s.boxes.get(0);
				double cz = (b[2] + b[5]) / 2, h = b[4], half = (b[5] - b[2]) / 2;
				double[] seat = info.seat(0) != null ? info.seat(0) : new double[] {0, f.hauteur() * 0.75, 0};
				double[] focus = {0, Math.max(seat[1] + 1.2, h * 0.6), cz};
				double d = Math.max(f.camera().distance(), half + 2.0), hh = Math.max(0.3, f.camera().hauteur());
				VehicleFraming.Framing fr = VehicleFraming.fromRadius(Math.hypot(d, hh), Math.toDegrees(Math.atan2(hh, d)), 1, 1);
				double[] eye = {0, focus[1] + fr.height(), focus[2] - fr.distance()};
				out.add(new Scene(id, f, info.smokes(), eye, focus, s.walk, s.top));
			}
		}
		return out;
	}

	/**
	 * Ce qu'une monture fait de sa fumée à une vitesse : la plus courte approche avant et après, ce qui a changé, et la pente la
	 * plus forte d'une particule détournée (degrés depuis la verticale, par rapport à la monture : 1.54.10, R16).
	 */
	record Bilan(double avant, double apres, int telles, int detournees, int effacees, int total, double pente) {
		double partEffacee() {
			return total == 0 ? 0 : (double) effacees / total;
		}
	}

	/**
	 * {@code n} particules de cheminée (comme {@code MontureClientFx#smoke}) ou de jet ({@code MontureVieClient#steam}) à
	 * {@code speed} blocs par tick, pilotée ({@code vue}) ou non.
	 */
	static Bilan fume(Scene sc, double speed, boolean jet, int n, long seed) {
		return fume(sc, sc.eye, MontureFumeeVue.rayon(sc.visee()), speed, jet, n, seed);
	}

	/** Comme {@link #fume(Scene, double, boolean, int, long)}, l'œil en {@code eye}, {@code rayon} gardé libre autour de lui. */
	static Bilan fume(Scene sc, double[] eye, double rayon, double speed, boolean jet, int n, long seed) {
		Random r = new Random(seed);
		MontureFumeeVue.Genre g = jet ? MontureFumeeVue.Genre.NUAGE : MontureFumeeVue.Genre.of(sc.fiche.fumee());
		double[] vm = {0, 0, speed};
		MontureFumeeVue vue = new MontureFumeeVue(g, eye, vm, new double[] {1, 0}, rayon);
		double busy = Math.min(1, Math.abs(speed) / Math.max(1e-3, sc.top));
		boolean steam = g == MontureFumeeVue.Genre.NUAGE;
		double avant = Double.POSITIVE_INFINITY, apres = Double.POSITIVE_INFINITY, pente = 0;
		for (int i = 0; i < n; i++) {
			double[] s = sc.smokes.get(r.nextInt(sc.smokes.size()));
			double px = s[0] + (r.nextDouble() - 0.5) * 0.1, py = s[1], pz = s[2] + (r.nextDouble() - 0.5) * 0.1;
			double vx, vy, vz;
			if (jet) {
				vx = (r.nextDouble() - 0.5) * 0.08;
				vy = 0.12 + r.nextDouble() * 0.06;
				vz = (r.nextDouble() - 0.5) * 0.08;
			} else {
				vx = (r.nextDouble() - 0.5) * 0.02;
				vy = steam ? 0.06 + 0.05 * busy : 0.04 + 0.03 * busy;
				vz = speed * 0.5 + (r.nextDouble() - 0.5) * 0.02;
			}
			avant = Math.min(avant, vue.approche(px, py, pz, vx, vy, vz));
			int detournees = vue.detournees;
			double[] t = vue.tir(px, py, pz, vx, vy, vz);
			if (t != null) {
				apres = Math.min(apres, vue.approche(px, py, pz, t[0], t[1], t[2]));
				if (vue.detournees > detournees) {
					pente = Math.max(pente, vue.pente(t[0], t[1], t[2]));
				}
			}
		}
		return new Bilan(avant, apres, vue.telles, vue.detournees, vue.effacees, n, pente);
	}

	@Test
	void lesMonturesQuiFumentSontToutesVues() throws IOException {
		List<String> ids = scenes().stream().map(Scene::id).toList();
		for (String id : new String[] {"chameau_vapeur", "chariot_grue", "fourgon_blinde", "locomobile", "loup_vapeur", "moto_vapeur", "sanglier_mecanique",
				"smilodon_vapeur", "tortue_mecanique", "triceratops_mecanique"}) {
			assertTrue(ids.contains(id), id + " : ne fume plus ? " + ids);
		}
	}

	@Test
	void leDefautVuParV1EstReproduit() throws IOException {
		// sans la correction, à leur course, leur fumée passe tout près de la caméra
		for (Scene sc : scenes()) {
			for (String id : VUES_PAR_V1) {
				if (sc.id.equals(id)) {
					Bilan b = fume(sc, sc.top, false, 400, 1);
					assertTrue(b.avant < MontureFumeeVue.rayon(sc.visee()), id + " : " + b);
				}
			}
		}
	}

	@Test
	void aucuneFumeeNePasseDevantLaCamera() throws IOException {
		StringBuilder log = new StringBuilder();
		for (Scene sc : scenes()) {
			double rayon = MontureFumeeVue.rayon(sc.visee());
			for (double speed : new double[] {0, sc.walk, (sc.walk + sc.top) / 2, sc.top}) {
				for (boolean jet : new boolean[] {false, true}) {
					Bilan b = fume(sc, speed, jet, 400, 7);
					log.append(String.format(Locale.ROOT, "%-22s %s %.3f b/t  rayon %.2f  avant %.2f  après %.2f  telles %d, détournées %d, effacées %d%n", sc.id,
							jet ? "jet    " : "cheminée", speed, rayon, b.avant, b.apres, b.telles, b.detournees, b.effacees));
					assertTrue(b.apres >= rayon - 1e-9, sc.id + " " + speed + " : " + b);
					// la fumée reste visible : elle est détournée plutôt qu'effacée. 1.54.10 (R16) : jusqu'à 46 % effacés (le sifflet
					// de la locomobile à sa course, l'œil rattrapant sa fumée), d'où une borne d'un quart, puis de la moitié au-delà du
					// pas. 1.54.13 (R18) : 5 % au plus à toute vitesse (aucune n'en efface plus : MONTEES ; la plage de la caméra :
					// laFumeeResteVueSurTouteLaPlageDeLaCamera)
					assertTrue(b.partEffacee() <= 0.05, sc.id + " " + speed + (jet ? " jet" : "") + " : " + b + "\n" + log);
				}
			}
		}
		System.out.print(log);
	}

	/**
	 * 1.54.10 (R16) : la fumée détournée monte : à moins de 30° de la verticale à l'arrêt, de 45° en marche (par rapport à la
	 * monture). Revue A2j : en 1.54.9, les poussées sur le côté la couchaient à 55–68° (le fourgon), jusqu'au sol (la grue).
	 * La caméra de pilotage, puis des caméras au-dessus de la cheminée et un peu derrière (un pilote qui a rapproché la sienne et
	 * regarde de haut), où la fumée est détournée même à l'arrêt.
	 */
	@Test
	void laFumeeDetourneeMonte() throws IOException {
		StringBuilder log = new StringBuilder();
		int detournees = 0;
		for (Scene sc : scenes()) {
			double[] s0 = sc.smokes.get(0);
			double[][] yeux = {sc.eye, {s0[0] + 0.5, s0[1] + 4, s0[2]}, {s0[0] - 0.3, s0[1] + 3.5, s0[2] - 1.5}};
			for (int y = 0; y < yeux.length; y++) {
				double[] eye = yeux[y];
				double rayon = y == 0 ? MontureFumeeVue.rayon(sc.visee()) : MontureFumeeVue.RAYON_MIN;
				for (double speed : new double[] {0, sc.walk, (sc.walk + sc.top) / 2, sc.top}) {
					for (boolean jet : new boolean[] {false, true}) {
						Bilan b = fume(sc, eye, rayon, speed, jet, 300, 11);
						detournees += b.detournees;
						double max = speed == 0 ? 30 : 45;
						log.append(String.format(Locale.ROOT, "%-22s %s %.3f b/t  pente %4.1f°  détournées %d, effacées %d%n", sc.id, jet ? "jet    " : "cheminée",
								speed, b.pente, b.detournees, b.effacees));
						assertTrue(b.pente < max, sc.id + " " + speed + (jet ? " jet" : "") + " : la fumée détournée se couche à " + b.pente + "°\n" + log);
					}
				}
			}
		}
		// les caméras rapprochées détournent bien de la fumée (sinon le test ne vérifierait rien)
		assertTrue(detournees > 1000, "détournées : " + detournees + "\n" + log);
		System.out.print(log);
	}

	@Test
	void lesPousseesSontBorneesParLaPente() {
		// une particule qui monte à 0,1 bloc par tick, la monture à l'arrêt (l'œil au-dessus) puis en marche (l'œil derrière) :
		// la pente donnée par la poussée reste sous sa borne
		for (double speed : new double[] {0, 0.25}) {
			MontureFumeeVue v = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, speed == 0 ? new double[] {0.3, 4.5, -0.5} : new double[] {0.3, 3.5, -3.5},
					new double[] {0, 0, speed}, new double[] {1, 0}, 1.5);
			assertEquals(speed == 0 ? MontureFumeeVue.PENTE_ARRET : MontureFumeeVue.PENTE_MARCHE, v.penteMax(), 0);
			for (int k = 0; k < 40; k++) {
				// seules les particules détournées : celles qui passent loin traînent derrière la monture, comme avant
				int d = v.detournees;
				double[] t = v.tir(0.05 * (k - 20), 2, 0, 0.003 * (k % 7 - 3), 0.1 / MontureFumeeVue.MONTEE, speed * 0.5);
				if (t != null && v.detournees > d) {
					assertTrue(v.pente(t[0], t[1], t[2]) <= v.penteMax() + 1e-9, speed + " " + k + " : " + v.pente(t[0], t[1], t[2]));
				}
			}
			assertTrue(v.detournees > 0, "rien de détourné à " + speed);
		}
		assertEquals(90, new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, new double[] {0, 0, 0}, new double[] {0, 0, 0}, new double[] {1, 0}, 1).pente(0.1, 0, 0), 0);
	}

	@Test
	void aLArretRienNeChange() throws IOException {
		// la fumée monte droit, loin derrière elle : le pilote la voit comme les autres
		for (Scene sc : scenes()) {
			Bilan b = fume(sc, 0, false, 200, 3);
			assertEquals(b.total, b.telles, sc.id + " : " + b);
		}
	}

	@Test
	void leTirGardeCeQuiPasseLoin() {
		MontureFumeeVue v = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, new double[] {0, 3, -6}, new double[] {0, 0, 0.3}, new double[] {1, 0}, 2);
		// une particule qui part devant, vers le haut : loin de l'œil, sa vitesse ne change pas
		assertArrayEquals(new double[] {0, 0.3, 0.6}, v.tir(0, 2, 2, 0, 0.3, 0.6), 0);
		// une particule lâchée sur le chemin de l'œil : détournée, puis loin de lui, sans se coucher (1.54.10, R16)
		double[] t = v.tir(0, 3, -2, 0, 0.1, 0);
		assertNotNull(t);
		assertTrue(v.approche(0, 3, -2, t[0], t[1], t[2]) >= 2);
		assertTrue(v.pente(t[0], t[1], t[2]) <= MontureFumeeVue.PENTE_MARCHE + 1e-9);
		assertEquals(1, v.telles);
		assertEquals(1, v.detournees);
		// une particule née dans l'œil : rien ne l'en éloigne assez vite, elle ne naît pas
		assertNull(v.tir(0, 3, -6, 0, 0, 0));
		assertEquals(1, v.effacees);
	}

	@Test
	void lApprocheSuitLOeilQuiAvance() {
		// l'œil 5 blocs derrière, la monture à 0,25 bloc par tick, la particule immobile (sans frottement qui compte) : l'œil
		// la traverse
		MontureFumeeVue v = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, new double[] {0, 0, -5}, new double[] {0, 0, 0.25}, new double[] {1, 0}, 1);
		assertEquals(0, v.approche(0, 0, 0, 0, 0, 0), 1e-9);
		// l'œil immobile : la particule qui s'en va s'en éloigne
		MontureFumeeVue w = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, new double[] {0, 0, -5}, new double[] {0, 0, 0}, new double[] {1, 0}, 1);
		assertEquals(5, w.approche(0, 0, 0, 0, 0, 0.1), 1e-9);
		// la fumée monte d'elle-même : 0,004 bloc par tick par tick, freinée
		MontureFumeeVue s = new MontureFumeeVue(MontureFumeeVue.Genre.FUMEE, new double[] {0, 10, 0}, new double[] {0, 0, 0}, new double[] {1, 0}, 1);
		assertTrue(s.approche(0, 0, 0, 0, 0, 0) < 10);
		assertEquals(MontureFumeeVue.RAYON_MIN, MontureFumeeVue.rayon(1), 0);
		assertEquals(MontureFumeeVue.RAYON_MAX, MontureFumeeVue.rayon(100), 0);
		assertEquals(0.35 * 7, MontureFumeeVue.rayon(7), 1e-12);
		assertEquals(MontureFumeeVue.Genre.NUAGE, MontureFumeeVue.Genre.of("vapeur"));
		assertEquals(MontureFumeeVue.Genre.FUMEE, MontureFumeeVue.Genre.of("fumee"));
		assertEquals(MontureFumeeVue.Genre.GROSSE_FUMEE, MontureFumeeVue.Genre.of("noire"));
	}

	// ------------------------------------------------------------------ 1.54.11 (R17) : la vapeur près des cavaliers

	/** Les pieds d'un joueur assis : 0,6 bloc sous la selle (le point d'attache des joueurs du jeu) ; son œil à 1,62 au-dessus. */
	static final double SELLE_PIEDS = 0.6, OEIL = 1.62;

	/** Les pieds des cavaliers de toutes les places d'une monture (comme {@code MontureEntity#seatLocal} les place). */
	static List<double[]> pieds(Scene sc) throws IOException {
		MontureModelInfo info = MontureModelInfo.parse(Files.readString(MODELS.resolve(sc.id() + ".bbmodel"), StandardCharsets.UTF_8), sc.fiche().echelle());
		List<double[]> out = new ArrayList<>();
		double[] s0 = info.seat(0) != null ? info.seat(0) : new double[] {0, sc.fiche().hauteur() * 0.75, 0};
		for (int i = 0; i < sc.fiche().places(); i++) {
			double[] s = info.seat(i) != null ? info.seat(i) : new double[] {i % 2 == 1 ? 0.35 : -0.35, s0[1], s0[2] - 0.7 * ((i + 1) / 2)};
			out.add(new double[] {s[0], s[1] - SELLE_PIEDS, s[2]});
		}
		return out;
	}

	/**
	 * Le vrai vol d'une particule lancée, comme le jeu la fait aller : chaque tick, la montée de son genre, l'avance, le
	 * frottement ; puis un nuage ({@code cloud}) au-dessus des pieds du cavalier le plus proche, à moins de 2 blocs, descend
	 * d'un cinquième de l'écart et sa vitesse verticale prend celle du cavalier (la monture roule à plat). La fumée blanche
	 * monte d'elle-même, rien ne l'attire. Rend {ce qu'elle descend au plus sous son point de départ (blocs, positif : elle
	 * descend), la pente la plus forte de son écart sur le côté contre sa montée (degrés depuis la verticale, à partir du
	 * cinquième tick ; 90 : elle ne monte pas)}.
	 */
	static double[] vol(double[] p, MontureFumeeVue.Lancer t, MontureFumeeVue.Genre genre, double[] vm, List<double[]> pieds) {
		MontureFumeeVue.Genre g = t.blanche() ? MontureFumeeVue.Genre.FUMEE : genre;
		boolean nuage = !t.blanche() && genre == MontureFumeeVue.Genre.NUAGE;
		double x = p[0], y = p[1], z = p[2], vx = t.vx(), vy = t.vy(), vz = t.vz(), bas = 0, pente = 0;
		for (int k = 1; k <= g.vie; k++) {
			vy += g.montee;
			x += vx;
			y += vy;
			z += vz;
			vx *= g.frottement;
			vy *= g.frottement;
			vz *= g.frottement;
			if (nuage) {
				double best = MontureFumeeVue.ATTIRANCE * MontureFumeeVue.ATTIRANCE, fy = Double.NaN;
				for (double[] f : pieds) {
					double dx = x - f[0] - vm[0] * k, dy = y - f[1] - vm[1] * k, dz = z - f[2] - vm[2] * k, dd = dx * dx + dy * dy + dz * dz;
					if (dd <= best) {
						best = dd;
						fy = f[1] + vm[1] * k;
					}
				}
				if (Double.isFinite(fy) && y > fy) {
					y += (fy - y) * 0.2;
					vy += (vm[1] - vy) * 0.2;
				}
			}
			bas = Math.max(bas, p[1] - y);
			if (k >= 5) {
				double cote = Math.abs(x - p[0]), monte = y - p[1];
				pente = Math.max(pente, monte <= 1e-9 ? 90 : Math.toDegrees(Math.atan2(cote, monte)));
			}
		}
		return new double[] {bas, pente};
	}

	/**
	 * Le défaut de la grue en 1.54.11 (captures {@code 3_mouvement}) : sa cheminée est à moins de 2 blocs des pieds de ses
	 * cavaliers ; ses nuages descendaient jusqu'à eux puis traînaient au ras du sol. Elle roule au pas et à sa course, son
	 * pilote seul puis ses deux places prises, vue par son pilote (la caméra de pilotage) et par un passant. Plus aucune
	 * particule ne descend sous son point de départ ; le panache reste à moins de 45° de la verticale sur le côté ; la caméra
	 * du pilote reste dégagée. Avant (le nuage lancé tel quel), le même vol descendait de plus d'un demi-bloc.
	 */
	@Test
	void laVapeurDeLaGrueNeTombePlus() throws IOException {
		Scene sc = scenes().stream().filter(x -> x.id().equals("chariot_grue")).findFirst().orElseThrow();
		assertEquals(MontureFumeeVue.Genre.NUAGE, MontureFumeeVue.Genre.of(sc.fiche().fumee()), "la grue fume de la vapeur (le nuage du jeu)");
		List<double[]> tous = pieds(sc);
		double avant = 0;
		for (List<double[]> pieds : List.of(tous.subList(0, 1), tous)) {
			for (double speed : new double[] {sc.walk(), sc.top()}) {
				for (boolean pilote : new boolean[] {true, false}) {
					Random r = new Random(17);
					double[] vm = {0, 0, speed};
					double rayon = MontureFumeeVue.rayon(sc.visee());
					MontureFumeeVue vue = pilote ? new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, sc.eye(), vm, new double[] {1, 0}, rayon) : null;
					double busy = Math.min(1, speed / Math.max(1e-3, sc.top())), bas = 0, pente = 0;
					int blanches = 0, n = 0;
					for (int i = 0; i < 400; i++) {
						double[] s = sc.smokes().get(r.nextInt(sc.smokes().size()));
						double[] p = {s[0] + (r.nextDouble() - 0.5) * 0.1, s[1], s[2] + (r.nextDouble() - 0.5) * 0.1};
						double vx = (r.nextDouble() - 0.5) * 0.02, vy = 0.06 + 0.05 * busy, vz = speed * 0.5 + (r.nextDouble() - 0.5) * 0.02;
						avant = Math.max(avant, vol(p, new MontureFumeeVue.Lancer(vx, vy, vz, false), MontureFumeeVue.Genre.NUAGE, vm, pieds)[0]);
						MontureFumeeVue.Lancer t = MontureFumeeVue.lancer(vue, MontureFumeeVue.Genre.NUAGE, p[0], p[1], p[2], vx, vy, vz, vm, pieds);
						if (t == null) {
							continue;
						}
						n++;
						blanches += t.blanche() ? 1 : 0;
						double[] v = vol(p, t, MontureFumeeVue.Genre.NUAGE, vm, pieds);
						bas = Math.max(bas, v[0]);
						pente = Math.max(pente, v[1]);
						if (vue != null) {
							MontureFumeeVue.Genre g = t.blanche() ? MontureFumeeVue.Genre.FUMEE : MontureFumeeVue.Genre.NUAGE;
							assertTrue(vue.approche(g, p[0], p[1], p[2], t.vx(), t.vy(), t.vz()) >= rayon - 1e-9, "la caméra du pilote reste dégagée");
						}
					}
					String nom = String.format(Locale.ROOT, "grue, %d cavalier(s), %.3f b/t, %s : %d lancées dont %d en fumée blanche, descend de %.2f, pente %.1f°",
							pieds.size(), speed, pilote ? "vue du pilote" : "vue d'un passant", n, blanches, bas, pente);
					System.out.println(nom);
					assertTrue(n > 200, nom);
					assertEquals(n, blanches, nom + " : sa cheminée est près des pieds de ses cavaliers");
					assertTrue(bas <= 0.02, nom + " : une particule descend sous sa cheminée");
					assertTrue(pente < 45, nom + " : le panache se couche");
				}
			}
		}
		System.out.println("avant (le nuage tel quel) : jusqu'à " + String.format(Locale.ROOT, "%.2f", avant) + " bloc sous la cheminée");
		assertTrue(avant > 0.5, "le vol du nuage tel quel reproduit le défaut de 1.54.11 : " + avant);
	}

	/**
	 * La cheminée de la grue est à moins de 1 bloc de l'œil de son pilote en vue à la première personne : aucune vapeur ne
	 * l'atteint (rien ne naît dans le rayon de l'œil), en marche comme à l'arrêt ; ce qui naît ne descend pas.
	 */
	@Test
	void laVapeurNEntrePasDansLOeilDuPiloteDeLaGrue() throws IOException {
		Scene sc = scenes().stream().filter(x -> x.id().equals("chariot_grue")).findFirst().orElseThrow();
		List<double[]> pieds = pieds(sc);
		double[] eye = {pieds.get(0)[0], pieds.get(0)[1] + OEIL, pieds.get(0)[2]};
		double proche = Double.MAX_VALUE;
		for (double[] s : sc.smokes()) {
			proche = Math.min(proche, Math.sqrt(Math.pow(s[0] - eye[0], 2) + Math.pow(s[1] - eye[1], 2) + Math.pow(s[2] - eye[2], 2)));
		}
		assertTrue(proche < 1.2, "la cheminée près de l'œil : " + proche);
		for (double speed : new double[] {0, sc.walk(), sc.top()}) {
			Random r = new Random(5);
			double[] vm = {0, 0, speed};
			MontureFumeeVue vue = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, eye, vm, new double[] {1, 0}, MontureFumeeVue.RAYON_MIN);
			for (int i = 0; i < 200; i++) {
				double[] s = sc.smokes().get(r.nextInt(sc.smokes().size()));
				double[] p = {s[0] + (r.nextDouble() - 0.5) * 0.1, s[1], s[2] + (r.nextDouble() - 0.5) * 0.1};
				double vx = (r.nextDouble() - 0.5) * 0.02, vy = 0.06 + 0.05 * Math.min(1, speed / sc.top()), vz = speed * 0.5 + (r.nextDouble() - 0.5) * 0.02;
				MontureFumeeVue.Lancer t = MontureFumeeVue.lancer(vue, MontureFumeeVue.Genre.NUAGE, p[0], p[1], p[2], vx, vy, vz, vm, pieds);
				if (t != null) {
					MontureFumeeVue.Genre g = t.blanche() ? MontureFumeeVue.Genre.FUMEE : MontureFumeeVue.Genre.NUAGE;
					assertTrue(vue.approche(g, p[0], p[1], p[2], t.vx(), t.vy(), t.vz()) >= MontureFumeeVue.RAYON_MIN - 1e-9, "dans l'œil du pilote");
					assertTrue(vol(p, t, MontureFumeeVue.Genre.NUAGE, vm, pieds)[0] <= 0.02, "elle descend");
				}
			}
			System.out.println(String.format(Locale.ROOT, "grue, œil à %.2f bloc de la cheminée, %.3f b/t : %d effacées sur 200", proche, speed, vue.effacees));
		}
	}

	/**
	 * Toutes les montures qui fument, toutes leurs places prises, au pas et à leur course, vues par leur pilote et par un
	 * passant : aucune fumée ne descend sous son point de départ. Celles dont la cheminée est loin de leurs cavaliers (le
	 * fourgon) gardent le nuage du jeu.
	 */
	@Test
	void aucuneFumeeNeDescendVersLesCavaliers() throws IOException {
		for (Scene sc : scenes()) {
			List<double[]> pieds = pieds(sc);
			MontureFumeeVue.Genre genre = MontureFumeeVue.Genre.of(sc.fiche().fumee());
			boolean steam = genre == MontureFumeeVue.Genre.NUAGE;
			int blanches = 0, n = 0;
			double bas = 0;
			for (double speed : new double[] {sc.walk(), sc.top()}) {
				for (boolean pilote : new boolean[] {true, false}) {
					Random r = new Random(23);
					double[] vm = {0, 0, speed};
					MontureFumeeVue vue = pilote ? new MontureFumeeVue(genre, sc.eye(), vm, new double[] {1, 0}, MontureFumeeVue.rayon(sc.visee())) : null;
					double busy = Math.min(1, speed / Math.max(1e-3, sc.top()));
					for (int i = 0; i < 200; i++) {
						double[] s = sc.smokes().get(r.nextInt(sc.smokes().size()));
						double[] p = {s[0] + (r.nextDouble() - 0.5) * 0.1, s[1], s[2] + (r.nextDouble() - 0.5) * 0.1};
						double vx = (r.nextDouble() - 0.5) * 0.02, vy = steam ? 0.06 + 0.05 * busy : 0.04 + 0.03 * busy, vz = speed * 0.5 + (r.nextDouble() - 0.5) * 0.02;
						MontureFumeeVue.Lancer t = MontureFumeeVue.lancer(vue, genre, p[0], p[1], p[2], vx, vy, vz, vm, pieds);
						if (t != null) {
							n++;
							blanches += t.blanche() ? 1 : 0;
							bas = Math.max(bas, vol(p, t, genre, vm, pieds)[0]);
						}
					}
				}
			}
			String nom = String.format(Locale.ROOT, "%s (%s) : %d lancées dont %d en fumée blanche, descend de %.2f", sc.id(), sc.fiche().fumee(), n, blanches, bas);
			System.out.println(nom);
			assertTrue(bas <= 0.02, nom);
			if (!steam) {
				assertEquals(0, blanches, nom + " : seule la vapeur change");
			}
			if (sc.id().equals("fourgon_blinde")) {
				assertEquals(0, blanches, nom + " : sa cheminée est loin de ses cavaliers, il garde le nuage");
			}
		}
	}

	/**
	 * R21 : une vapeur qui part en fumée blanche en lance une bouffée ({@link MontureFumeeVue#bouffee}, {@link MontureFumeeVue#BLANCHES}).
	 * Toutes les montures à vapeur, toutes leurs places prises, au pas et à leur course, vues par leur pilote et par un
	 * passant, cheminée et jets. La couverture de l'image est comptée par particule émise, un nuage valant 1 et une fumée
	 * blanche {@link MontureFumeeVue#COUVERTURE_BLANCHE} : avant (R17, un seul flocon), 0,08 dès que la vapeur partait en
	 * fumée blanche. Désormais, la grue et les animaux montés en gardent au moins 60 % au pas, sans jamais dépasser le nuage
	 * qu'ils remplacent. Aucune particule n'entre dans l'œil du pilote, aucune ne descend sous son point de départ, toutes
	 * celles d'une bouffée sont blanches.
	 */
	@Test
	void laVapeurBlancheGardeSaPresence() throws IOException {
		assertEquals(MontureFumeeVue.COUVERTURE_BLANCHE, Math.pow(0.75 / 1.875, 2) * 0.5, 0.001, "une fumée blanche : 0,4 fois la taille d'un nuage, la moitié de sa vie");
		StringBuilder table = new StringBuilder("couverture de la vapeur (un nuage = 1), avant R21 / R21, au pas et à la course, vue du pilote :\n");
		int vues = 0;
		for (Scene sc : scenes()) {
			if (MontureFumeeVue.Genre.of(sc.fiche().fumee()) != MontureFumeeVue.Genre.NUAGE) {
				continue;
			}
			List<double[]> pieds = pieds(sc);
			StringBuilder ligne = new StringBuilder();
			boolean blanchit = false;
			for (double speed : new double[] {sc.walk(), sc.top()}) {
				for (boolean jet : new boolean[] {false, true}) {
					for (boolean pilote : new boolean[] {true, false}) {
						Random r = new Random(41);
						double[] vm = {0, 0, speed};
						double rayon = MontureFumeeVue.rayon(sc.visee());
						MontureFumeeVue vue = pilote ? new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, sc.eye(), vm, new double[] {1, 0}, rayon) : null;
						double busy = Math.min(1, speed / Math.max(1e-3, sc.top())), avant = 0, apres = 0, bas = 0;
						int n = 400, bouffees = 0, flocons = 0;
						for (int i = 0; i < n; i++) {
							double[] sm = sc.smokes().get(r.nextInt(sc.smokes().size()));
							double px = sm[0] + (r.nextDouble() - 0.5) * 0.1, py = sm[1], pz = sm[2] + (r.nextDouble() - 0.5) * 0.1, vx, vy, vz;
							if (jet) {
								vx = (r.nextDouble() - 0.5) * 0.08;
								vy = 0.12 + r.nextDouble() * 0.06;
								vz = (r.nextDouble() - 0.5) * 0.08;
							} else {
								vx = (r.nextDouble() - 0.5) * 0.02;
								vy = 0.06 + 0.05 * busy;
								vz = speed * 0.5 + (r.nextDouble() - 0.5) * 0.02;
							}
							List<double[]> qs = MontureFumeeVue.bouffee(vue, MontureFumeeVue.Genre.NUAGE, px, py, pz, vx, vy, vz, vm, pieds, r);
							if (qs.isEmpty()) {
								continue;
							}
							boolean blanche = qs.get(0)[6] > 0;
							avant += blanche ? MontureFumeeVue.COUVERTURE_BLANCHE : 1;
							if (blanche) {
								bouffees++;
								flocons += qs.size();
							}
							for (double[] q : qs) {
								assertEquals(blanche, q[6] > 0, sc.id() + " : une bouffée est toute blanche, ou c'est un nuage seul");
								apres += q[6] > 0 ? MontureFumeeVue.COUVERTURE_BLANCHE : 1;
								MontureFumeeVue.Lancer t = new MontureFumeeVue.Lancer(q[3], q[4], q[5], q[6] > 0);
								double[] p0 = {q[0], q[1], q[2]};
								bas = Math.max(bas, vol(p0, t, MontureFumeeVue.Genre.NUAGE, vm, pieds)[0]);
								if (vue != null) {
									MontureFumeeVue.Genre g = t.blanche() ? MontureFumeeVue.Genre.FUMEE : MontureFumeeVue.Genre.NUAGE;
									assertTrue(vue.approche(g, q[0], q[1], q[2], q[3], q[4], q[5]) >= rayon - 1e-9, sc.id() + " : dans l'œil du pilote");
								}
							}
						}
						String nom = String.format(Locale.ROOT, "%s, %.3f b/t, %s, %s : %d bouffées blanches de %.1f flocons, couverture %.2f → %.2f, descend de %.2f",
								sc.id(), speed, jet ? "jets" : "cheminée", pilote ? "pilote" : "passant", bouffees, bouffees == 0 ? 0.0 : (double) flocons / bouffees,
								avant / n, apres / n, bas);
						assertTrue(bas <= 0.02, nom + " : une particule descend");
						assertTrue(apres / n <= 1 + 1e-9, nom + " : plus dense que le nuage qu'elle remplace");
						if (bouffees > n / 2) {
							blanchit = true;
							assertTrue(apres / n >= 0.6, nom + " : la vapeur blanche ne se voit pas assez");
							assertTrue((double) flocons / bouffees >= MontureFumeeVue.BLANCHES * 0.8, nom + " : des bouffées trop maigres");
						}
						if (pilote && !jet) {
							ligne.append(String.format(Locale.ROOT, "  %.2f / %.2f", avant / n, apres / n));
							vues++;
						}
					}
				}
			}
			table.append(String.format(Locale.ROOT, "  %-22s%s%s%n", sc.id(), ligne, blanchit ? "" : "  (le nuage reste, loin des cavaliers)"));
		}
		System.out.print(table);
		assertTrue(vues >= 8, "les montures à vapeur : " + vues / 2);
	}

	/**
	 * R21 : vue de la caméra de pilotage (par défaut), le panache du fourgon à sa course ne penche plus qu'une douzaine de
	 * degrés à l'écran, moins de 30° pour chaque particule (revue A2k : environ 45° sur la capture {@code 3_mouvement} de
	 * 1.54.14 ; 46° en moyenne avec la poussée d'abord bornée à 40°). La pente à l'écran est celle du chemin de chaque
	 * particule, de son point de départ à sa place de 10 à 30 ticks plus tard, vue de la caméra qui avance avec la monture.
	 * Les particules détournées partent à {@link MontureFumeeVue#PENTE_DOUCE} de la verticale au plus, chez toutes les montures
	 * qui fument, avec la caméra par défaut ; la pente de 40° ne sert qu'ailleurs dans la plage de la caméra
	 * ({@link #laFumeeResteVueSurTouteLaPlageDeLaCamera}).
	 */
	@Test
	void lePanacheDuFourgonNePenchePlusALEcran() throws IOException {
		MontureFumeeVue arret = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, new double[] {0, 3, -3}, new double[] {0, 0, 0}, new double[] {1, 0}, 1.5);
		MontureFumeeVue marche = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, new double[] {0, 3, -3}, new double[] {0, 0, 0.2}, new double[] {1, 0}, 1.5);
		assertArrayEquals(new double[] {MontureFumeeVue.PENTE_ARRET}, arret.pentes(), 0);
		assertArrayEquals(new double[] {MontureFumeeVue.PENTE_DOUCE, MontureFumeeVue.PENTE_MARCHE}, marche.pentes(), 0);
		for (Scene sc : scenes()) {
			for (double speed : new double[] {sc.walk(), (sc.walk() + sc.top()) / 2, sc.top()}) {
				double[] ecran = ecran(sc, speed);
				String nom = String.format(Locale.ROOT, "%s, %.3f b/t : penche de %.0f° à l'écran en moyenne, %.0f° au plus, pente %.1f°", sc.id(), speed, ecran[0], ecran[1], ecran[2]);
				System.out.println(nom);
				assertTrue(ecran[2] <= MontureFumeeVue.PENTE_DOUCE + 1e-9, nom + " : la caméra par défaut n'a pas besoin de la pente de 40°");
				if (sc.id().equals("fourgon_blinde")) {
					assertTrue(ecran[0] <= 15 && ecran[1] <= 30, nom + " : le panache du fourgon se couche");
				}
			}
		}
	}

	/**
	 * V2o : à la caméra par défaut, le panache du chameau, de la locomobile, du loup, du sanglier, du smilodon et du
	 * tricératops penchait à leur course de 30 à 43° à l'écran en moyenne (R21), jusqu'à 49° pour une particule. La poussée
	 * sur le côté, essayée à la montée de 1,8 avant celle de 2,6 sans poussée, couchait la vapeur de 17 à 30° de côté ; la
	 * traîne (la vapeur, plus lente que la monture, revient vers la caméra : 0,5 à 0,9 bloc en arrière par bloc de montée) et
	 * la perspective en faisaient 30 à 43° à l'écran. Sans la poussée, 2 à 11°. Les deux montées sans poussée passent
	 * désormais avant toute poussée, et la poussée à l'opposé de l'œil avant celle sur le côté
	 * ({@link MontureFumeeVue#tir(MontureFumeeVue.Genre, double, double, double, double, double, double)}). Comme celui du fourgon,
	 * chacun de ces panaches penche de 15° au plus à l'écran en moyenne, de 25° au plus pour une particule, au pas, à mi-vitesse
	 * et à la course ; à sa course, il traîne encore en arrière, d'au moins 10° depuis la verticale vu de côté (par rapport à la
	 * monture) : il monte, sans se coucher.
	 */
	@Test
	void lesSixPanachesMontentALEcran() throws IOException {
		List<String> six = List.of("chameau_vapeur", "locomobile", "loup_vapeur", "sanglier_mecanique", "smilodon_vapeur", "triceratops_mecanique");
		int vus = 0;
		for (Scene sc : scenes()) {
			boolean fourgon = sc.id().equals("fourgon_blinde");
			if (!six.contains(sc.id()) && !fourgon) {
				continue;
			}
			vus++;
			for (double speed : new double[] {sc.walk(), (sc.walk() + sc.top()) / 2, sc.top()}) {
				double[] ecran = ecran(sc, speed);
				String nom = String.format(Locale.ROOT, "%s, %.3f b/t : penche de %.0f° à l'écran en moyenne, %.0f° au plus, traîne de %.0f°", sc.id(), speed, ecran[0],
						ecran[1], ecran[3]);
				System.out.println(nom);
				assertTrue(ecran[0] <= 15 && ecran[1] <= 25, nom + " : le panache se couche à l'écran");
				if (speed == sc.top() && !fourgon) {
					assertTrue(ecran[3] >= 10, nom + " : le panache ne traîne plus derrière la monture");
				}
			}
		}
		assertEquals(six.size() + 1, vus, "des montures manquent");
	}

	/**
	 * La pente du panache à l'écran de la caméra de pilotage par défaut (degrés depuis la verticale de l'image) : {moyenne,
	 * plus forte, pente la plus forte d'une particule détournée par rapport à la monture, traîne}. V2o : la traîne, la pente
	 * moyenne de son chemin vu de côté par rapport à la monture (degrés depuis la verticale, positive : en arrière), sur les
	 * mêmes ticks.
	 */
	static double[] ecran(Scene sc, double speed) throws IOException {
		Random r = new Random(7);
		MontureFumeeVue.Genre g0 = MontureFumeeVue.Genre.of(sc.fiche().fumee());
		double[] vm = {0, 0, speed}, e = sc.eye(), f = sc.focus();
		MontureFumeeVue vue = new MontureFumeeVue(g0, e, vm, new double[] {1, 0}, MontureFumeeVue.rayon(sc.visee()));
		List<double[]> pieds = pieds(sc);
		double[] av = unit(new double[] {f[0] - e[0], f[1] - e[1], f[2] - e[2]});
		double[] dr = unit(new double[] {-av[2], 0, av[0]}), ha = {dr[1] * av[2] - dr[2] * av[1], dr[2] * av[0] - dr[0] * av[2], dr[0] * av[1] - dr[1] * av[0]};
		double busy = Math.min(1, speed / Math.max(1e-3, sc.top())), somme = 0, plus = 0, pente = 0, traine = 0;
		int n = 0;
		for (int i = 0; i < 300; i++) {
			double[] s = sc.smokes().get(r.nextInt(sc.smokes().size()));
			double px = s[0] + (r.nextDouble() - 0.5) * 0.1, py = s[1], pz = s[2] + (r.nextDouble() - 0.5) * 0.1;
			double vx = (r.nextDouble() - 0.5) * 0.02, vy = g0 == MontureFumeeVue.Genre.NUAGE ? 0.06 + 0.05 * busy : 0.04 + 0.03 * busy;
			double vz = speed * 0.5 + (r.nextDouble() - 0.5) * 0.02;
			int d0 = vue.detournees;
			MontureFumeeVue.Lancer t = MontureFumeeVue.lancer(vue, g0, px, py, pz, vx, vy, vz, vm, pieds);
			if (t == null) {
				continue;
			}
			if (vue.detournees > d0) {
				pente = Math.max(pente, vue.pente(t.vx(), t.vy(), t.vz()));
			}
			MontureFumeeVue.Genre g = t.blanche() ? MontureFumeeVue.Genre.FUMEE : g0;
			double[] s0 = projette(new double[] {px, py, pz}, e, av, dr, ha);
			double x = px, y = py, z = pz, wx = t.vx(), wy = t.vy(), wz = t.vz(), acc = 0, arriere = 0;
			int m = 0;
			for (int k = 1; k <= Math.min(30, g.vie); k++) {
				wy += g.montee;
				x += wx;
				y += wy;
				z += wz;
				wx *= g.frottement;
				wy *= g.frottement;
				wz *= g.frottement;
				if (k >= 10) {
					double[] q = projette(new double[] {x - vm[0] * k, y - vm[1] * k, z - vm[2] * k}, e, av, dr, ha);
					if (q[1] - s0[1] > 1e-6) {
						acc += Math.toDegrees(Math.atan2(Math.abs(q[0] - s0[0]), q[1] - s0[1]));
						arriere += Math.toDegrees(Math.atan2(pz - (z - vm[2] * k), y - py));
						m++;
					}
				}
			}
			if (m > 0) {
				somme += acc / m;
				plus = Math.max(plus, acc / m);
				traine += arriere / m;
				n++;
			}
		}
		return new double[] {somme / Math.max(1, n), plus, pente, traine / Math.max(1, n)};
	}

	private static double[] projette(double[] p, double[] e, double[] av, double[] dr, double[] ha) {
		double x = p[0] - e[0], y = p[1] - e[1], z = p[2] - e[2], d = x * av[0] + y * av[1] + z * av[2];
		return new double[] {(x * dr[0] + y * dr[1] + z * dr[2]) / d, (x * ha[0] + y * ha[1] + z * ha[2]) / d};
	}

	private static double[] unit(double[] a) {
		double n = Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]);
		return new double[] {a[0] / n, a[1] / n, a[2] / n};
	}

	// ------------------------------------------------------------------ 1.54.13 (R18) : toute la plage de la caméra du pilote

	/** Une caméra de pilotage : son œil (blocs, repère de la monture) et le rayon gardé libre autour de lui. */
	record Camera(String nom, double[] eye, double rayon) {
	}

	/**
	 * Les caméras que le pilote peut se donner ({@code PilotCameraRig}) : la distance de la fiche, cran de molette par cran
	 * ({@link PilotCameraRig#ZOOM_STEP}) entre les bornes du cadrage ({@link VehicleFraming#ZOOM_MIN} à
	 * {@link VehicleFraming#ZOOM_MAX}, jamais plus près que {@link VehicleFraming#ZOOM_CLOSEST}) ; l'élévation de
	 * {@link PilotCameraRig#MIN_ELEVATION} à {@link PilotCameraRig#MAX_ELEVATION} (dont celle de la fiche) ; l'orbite autour de
	 * la monture, de derrière à devant. La première est la caméra par défaut.
	 */
	static List<Camera> plage(Scene sc) {
		List<Camera> out = new ArrayList<>();
		out.add(new Camera("par défaut", sc.eye(), MontureFumeeVue.rayon(sc.visee())));
		double[] f = sc.focus();
		double r = sc.visee(), e0 = Math.toDegrees(Math.asin((sc.eye()[1] - f[1]) / r));
		double lo = Math.max(VehicleFraming.ZOOM_CLOSEST, r * VehicleFraming.ZOOM_MIN), hi = Math.max(lo + 1, r * VehicleFraming.ZOOM_MAX);
		for (int cran = -7; cran <= 7; cran++) {
			double d = Math.max(lo, Math.min(hi, r * Math.pow(PilotCameraRig.ZOOM_STEP, cran)));
			for (double el : new double[] {PilotCameraRig.MIN_ELEVATION, 0, 10, e0, 30, 40, 50, 60, 70, PilotCameraRig.MAX_ELEVATION}) {
				for (double orbite : new double[] {0, 20, 45, 90, 135, 180}) {
					double e = Math.toRadians(el), y = Math.toRadians(orbite), h = d * Math.cos(e);
					out.add(new Camera(String.format(Locale.ROOT, "molette %+d, élévation %.0f°, orbite %.0f°", cran, el, orbite),
							new double[] {h * Math.sin(y), f[1] + d * Math.sin(e), f[2] - h * Math.cos(y)}, MontureFumeeVue.rayon(d)));
				}
			}
		}
		return out;
	}

	/** La caméra à la première personne : l'œil du pilote assis, le rayon de sa distance au point visé. */
	static Camera premierePersonne(Scene sc, List<double[]> pieds) {
		double[] p = pieds.get(0), f = sc.focus();
		double[] eye = {p[0], p[1] + OEIL, p[2]};
		return new Camera("première personne", eye, MontureFumeeVue.rayon(Math.sqrt(Math.pow(eye[0] - f[0], 2) + Math.pow(eye[1] - f[1], 2) + Math.pow(eye[2] - f[2], 2))));
	}

	/**
	 * La part des particules émises que le pilote voit (lancées, {@link MontureFumeeVue#lancer}) sur {@code n}, de la cheminée
	 * ou des jets, son seul cavalier en selle ; chacune lancée reste hors du rayon de son œil (sinon l'assertion échoue).
	 */
	static double partVue(Scene sc, Camera c, double speed, boolean jet, List<double[]> pieds, int n, long seed) {
		Random r = new Random(seed);
		MontureFumeeVue.Genre genre = jet ? MontureFumeeVue.Genre.NUAGE : MontureFumeeVue.Genre.of(sc.fiche().fumee());
		boolean steam = genre == MontureFumeeVue.Genre.NUAGE;
		double[] vm = {0, 0, speed};
		MontureFumeeVue vue = new MontureFumeeVue(genre, c.eye(), vm, new double[] {1, 0}, c.rayon());
		double busy = Math.min(1, speed / Math.max(1e-3, sc.top()));
		int vues = 0;
		for (int i = 0; i < n; i++) {
			double[] s = sc.smokes().get(r.nextInt(sc.smokes().size()));
			double px = s[0] + (r.nextDouble() - 0.5) * 0.1, py = s[1], pz = s[2] + (r.nextDouble() - 0.5) * 0.1, vx, vy, vz;
			if (jet) {
				vx = (r.nextDouble() - 0.5) * 0.08;
				vy = 0.12 + r.nextDouble() * 0.06;
				vz = (r.nextDouble() - 0.5) * 0.08;
			} else {
				vx = (r.nextDouble() - 0.5) * 0.02;
				vy = steam ? 0.06 + 0.05 * busy : 0.04 + 0.03 * busy;
				vz = speed * 0.5 + (r.nextDouble() - 0.5) * 0.02;
			}
			MontureFumeeVue.Lancer t = MontureFumeeVue.lancer(vue, genre, px, py, pz, vx, vy, vz, vm, pieds);
			if (t != null) {
				vues++;
				MontureFumeeVue.Genre g = t.blanche() ? MontureFumeeVue.Genre.FUMEE : genre;
				double a = vue.approche(g, px, py, pz, t.vx(), t.vy(), t.vz());
				assertTrue(a >= c.rayon() - 1e-9, sc.id() + ", " + c.nom() + ", " + speed + " b/t : une particule à " + a + " de l'œil");
			}
		}
		return (double) vues / n;
	}

	/**
	 * Le défaut mesuré en 1.54.13 (R18) : la locomobile à sa course, la caméra reculée de trois crans de molette (12,1 blocs du
	 * point visé, 7,1 au-dessus du sol, rayon 4). L'œil, qui suit à 0,4 bloc par tick, rattrape sa vapeur au bout de 40 à
	 * 53 ticks. Telle quelle, elle passe 1,1 bloc sous l'œil ; portée en montant 1,8 fois plus vite, 1,1 bloc au-dessus ;
	 * poussée en plus sur le côté autant que le permet la pente de 40°, encore à 3,8 blocs. Avant les {@link MontureFumeeVue#MONTEES},
	 * aucune ne naissait chez le pilote. Montant 2,6 fois plus vite, elle passe 3 blocs au-dessus de l'œil, et avec la poussée
	 * à plus de 4 blocs.
	 */
	@Test
	void laLocomobileReculeeNePerdPlusSaVapeur() throws IOException {
		Scene sc = scenes().stream().filter(x -> x.id().equals("locomobile")).findFirst().orElseThrow();
		double[] f = sc.focus();
		double r = sc.visee(), e = Math.asin((sc.eye()[1] - f[1]) / r), d = r * Math.pow(PilotCameraRig.ZOOM_STEP, 3);
		double[] eye = {0, f[1] + d * Math.sin(e), f[2] - d * Math.cos(e)};
		double rayon = MontureFumeeVue.rayon(d), speed = sc.top();
		double[] vm = {0, 0, speed};
		MontureFumeeVue vue = new MontureFumeeVue(MontureFumeeVue.Genre.NUAGE, eye, vm, new double[] {1, 0}, rayon);
		double[] s = sc.smokes().get(0);
		double vy = 0.11, up = vy * MontureFumeeVue.MONTEE;
		// telle quelle, puis portée (la vitesse de la monture) en montant 1,8 fois plus vite
		assertTrue(vue.approche(s[0], s[1], s[2], 0, vy, speed * 0.5) < rayon);
		assertTrue(vue.approche(s[0], s[1], s[2], 0, up, speed) < rayon);
		// puis poussée sur le côté, dans toutes les directions, autant que le permet la pente : aucune ne suffisait
		double p = Math.tan(Math.toRadians(MontureFumeeVue.PENTE_MARCHE)) * up, best = 0;
		for (int k = 0; k < 16; k++) {
			double a = Math.PI * 2 * k / 16;
			best = Math.max(best, vue.approche(s[0], s[1], s[2], p * Math.cos(a), up, speed + p * Math.sin(a)));
		}
		System.out.println(String.format(Locale.ROOT, "locomobile reculée de trois crans, à sa course : rayon %.2f, au mieux %.2f avec la seule montée de 1,8", rayon, best));
		assertTrue(best < rayon, "le défaut est reproduit : " + best);
		// désormais elle naît, hors du rayon
		double[] t = vue.tir(s[0], s[1], s[2], 0, vy, speed * 0.5);
		assertNotNull(t, "la vapeur naît");
		assertTrue(vue.approche(s[0], s[1], s[2], t[0], t[1], t[2]) >= rayon - 1e-9);
		assertTrue(t[1] > up + 1e-9, "elle monte plus vite");
		assertTrue(vue.pente(t[0], t[1], t[2]) <= MontureFumeeVue.PENTE_MARCHE + 1e-9);
	}

	/**
	 * 1.54.13 (R18) : toutes les montures qui fument, sur toute la plage de la caméra du pilote ({@link #plage}), au pas, entre
	 * le pas et la course et à la course, la cheminée et les jets. Aucune particule n'entre dans le rayon de l'œil, et chaque
	 * caméra garde au moins 90 % de la fumée émise (en 1.54.13, sept caméras sur 900 n'en gardaient rien sur la locomobile,
	 * entre le pas et la course : molette reculée d'un à six crans, élévation de 22 à 40°). À l'arrêt, rien n'entre
	 * dans l'œil non plus. Le journal donne la part vue par le pilote de la locomobile, de la grue et du fourgon.
	 */
	@Test
	void laFumeeResteVueSurTouteLaPlageDeLaCamera() throws IOException {
		StringBuilder table = new StringBuilder("part de la fumée émise que voit le pilote (cheminée), à l'arrêt / au pas / à la course :\n");
		for (Scene sc : scenes()) {
			List<double[]> pieds = pieds(sc).subList(0, 1);
			List<Camera> cams = plage(sc);
			double[] vitesses = {0, sc.walk(), (sc.walk() + sc.top()) / 2, sc.top()};
			double[] pire = new double[vitesses.length];
			java.util.Arrays.fill(pire, 1);
			String[] ou = new String[vitesses.length];
			for (Camera c : cams) {
				for (int v = 0; v < vitesses.length; v++) {
					for (boolean jet : new boolean[] {false, true}) {
						double part = partVue(sc, c, vitesses[v], jet, pieds, 40, 31);
						if (!jet && part < pire[v]) {
							pire[v] = part;
							ou[v] = c.nom();
						}
						if (v > 0) {
							assertTrue(part >= 0.9, String.format(Locale.ROOT, "%s, %s, %.3f b/t%s : le pilote ne voit que %.0f %% de la fumée", sc.id(), c.nom(),
									vitesses[v], jet ? " (jets)" : "", part * 100));
						}
					}
				}
			}
			if (List.of("locomobile", "chariot_grue", "fourgon_blinde").contains(sc.id())) {
				Camera defaut = cams.get(0), premiere = premierePersonne(sc, pieds(sc));
				table.append(String.format(Locale.ROOT, "  %-15s par défaut %s ; la pire de %d caméras %s ; à la première personne %s%n", sc.id(),
						parts(sc, defaut, pieds), cams.size(), pires(pire), parts(sc, premiere, pieds)));
			}
		}
		System.out.print(table);
	}

	private static String parts(Scene sc, Camera c, List<double[]> pieds) {
		return String.format(Locale.ROOT, "%.0f / %.0f / %.0f %%", partVue(sc, c, 0, false, pieds, 200, 3) * 100, partVue(sc, c, sc.walk(), false, pieds, 200, 3) * 100,
				partVue(sc, c, sc.top(), false, pieds, 200, 3) * 100);
	}

	private static String pires(double[] pire) {
		return String.format(Locale.ROOT, "%.0f / %.0f / %.0f %%", pire[0] * 100, pire[1] * 100, pire[3] * 100);
	}
}
