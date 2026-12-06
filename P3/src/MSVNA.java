import java.util.*;

/** Multistart Variable Neighbourhood Ascent (Q4). */
public class MSVNA {
    /**
     * Repete (solucao aleatoria + VNA) ate encontrar o otimo global (todas as clausulas)
     * ou esgotar o orcamento. O VNA recebe o mesmo limite, pelo que um restart nunca o
     * ultrapassa.
     */
    static void run(MaxSat p, Random r, int kMax, long maxEvals) {
        while (p.evals < maxEvals && p.bestFit < p.m) {
            p.newRandom(r);
            if (p.fit < p.m && p.evals < maxEvals) VNA.run(p, r, kMax, maxEvals);
        }
        p.fillCheckpoints();
    }
}
