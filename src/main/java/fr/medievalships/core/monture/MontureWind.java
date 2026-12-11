package fr.medievalships.core.monture;

/**
 * 1.50.0 (équipe F) : le vent du monde pour le chariot à voile. Sa direction tourne lentement (un grand tour en
 * {@code ventRotationMinutes} environ, avec des sautes plus courtes), sa force varie doucement et monte avec la pluie et
 * plus encore avec l'orage. Il ne dépend que du temps du monde, de la pluie et de l'orage : le serveur et chaque client le
 * calculent à l'identique, sans rien envoyer.
 *
 * <p>La direction est celle vers laquelle le vent souffle, en lacet Minecraft (degrés, 0 = vers le sud +Z).
 */
public final class MontureWind {
	private MontureWind() {
	}

	/** Le vent à un instant : direction (lacet vers lequel il souffle, degrés) et force (0..1). */
	public record Wind(double yaw, double strength) {
	}

	/**
	 * Le vent à un instant.
	 *
	 * @param worldTicks      le temps du monde (ticks, continu)
	 * @param rain            la pluie (0..1, le gradient du monde)
	 * @param thunder         l'orage (0..1)
	 * @param rotationMinutes le temps d'un grand tour de la direction (minutes)
	 * @param force           le facteur de force du réglage (0..2)
	 */
	public static Wind at(double worldTicks, double rain, double thunder, double rotationMinutes, double force) {
		double period = Math.max(1, rotationMinutes) * 1200.0;
		double t = worldTicks;
		double turns = t / period;
		double yaw = 360.0 * turns + 55.0 * Math.sin(2 * Math.PI * t / (period * 0.37) + 1.3) + 20.0 * Math.sin(2 * Math.PI * t / (period * 0.11) + 0.4);
		double base = 0.45 + 0.22 * Math.sin(2 * Math.PI * t / (period * 0.53) + 2.1) + 0.08 * Math.sin(2 * Math.PI * t / 900.0);
		double r = clamp01(rain), th = clamp01(thunder);
		double s = base + 0.25 * r + 0.3 * th;
		s *= Double.isFinite(force) ? Math.max(0, Math.min(2, force)) : 1;
		return new Wind(wrap(yaw), clamp01(s));
	}

	/**
	 * L'efficacité de la voile selon l'angle entre le cap du véhicule et la direction du vent (degrés) : 1 vent arrière,
	 * environ 0,85 vent de travers (le largue porte bien), 0 vent debout.
	 */
	public static double efficiency(double headingYaw, double windYaw) {
		double a = Math.toRadians(wrap(windYaw - headingYaw));
		double c = Math.cos(a), s = Math.sin(a);
		return clamp01(0.5 + 0.5 * c + 0.35 * s * s);
	}

	/**
	 * La vitesse de pointe (blocs par seconde) d'un chariot à voile : celle du moteur d'appoint sans vent ou vent debout,
	 * jusqu'à {@code course} par vent fort et portant.
	 */
	public static double topSpeed(double appoint, double pas, double course, double strength, double efficiency) {
		double low = Math.max(0, Math.min(appoint, course));
		double sail = pas + (course - pas) * clamp01(strength) * clamp01(efficiency);
		return Math.max(low, Math.min(course, sail));
	}

	/** L'angle (degrés, -180..180) du vent vu du véhicule : 0 dans le dos, positif venant de sa gauche. */
	public static double relative(double headingYaw, double windYaw) {
		return wrap(windYaw - headingYaw);
	}

	static double wrap(double d) {
		double r = d % 360.0;
		if (r >= 180) {
			r -= 360;
		}
		if (r < -180) {
			r += 360;
		}
		return r;
	}

	private static double clamp01(double v) {
		return Double.isFinite(v) ? Math.max(0, Math.min(1, v)) : 0;
	}
}
