import java.util.*;

/** Multistart Variable Neighbourhood Ascent (Q4). */
public class MSVNA {
    /**
     * Repete (solucao aleatoria + VNA) ate encontrar o otimo global (todas as clausulas)
     * ou, no inicio de um restart, ja terem passado maxEvals avaliacoes (regra do P2).
     * A subida de um restart ja iniciado termina sempre, mesmo que passe de maxEvals;
     * nunca se inicia um restart depois de esgotado o orcamento.
     */
    static void run(MaxSat p, Random r, int kMax, long maxEvals) {
        while (p.evals < maxEvals && p.bestFit < p.m) {
            p.newRandom(r);
            if (p.fit < p.m) VNA.run(p, r, kMax, Long.MAX_VALUE);
        }
        p.fillCheckpoints();
    }
}
